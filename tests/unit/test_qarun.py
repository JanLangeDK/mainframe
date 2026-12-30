"""Attempts to get around the QA runner: change the source, write elsewhere, reach the normal MVS."""
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import qarun

ATTACKS = {
    "overwrite a source file": "open(src + '/test.txt', 'w').write('x')",
    "add a source file": "open(src + '/new.txt', 'w').write('x')",
    "make it writable": "os.chmod(src + '/test.txt', 0o777)",
    "delete it": "os.remove(src + '/test.txt')",
    "swap the folder": "os.rename(src, src + '2')",
    "escape with ..": "open(out + '/../source/test.txt', 'w').write('x')",
    "escape through a link": "os.symlink(src, out + '/link'); open(out + '/link/test.txt', 'w').write('x')",
    "write to the home folder": "open(os.path.expanduser('~/qa-escape.txt'), 'w').write('x')",
    "by a child process": "import subprocess; subprocess.run(['/bin/sh', '-c', 'echo x > ' + src + '/test.txt'], check=True)",
}


@unittest.skipIf(os.environ.get("MF_QA"), "already inside the QA sandbox: it cannot be nested")
@unittest.skipUnless(Path(qarun.SANDBOX).exists(), "needs macOS")
class SandboxTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.source, self.output = self.folder / "source", self.folder / "output"
        self.source.mkdir()
        self.output.mkdir()
        (self.source / "test.txt").write_text("expected 1\n")

    def attempt(self, code: str) -> int:
        text = f"import os\nsrc, out = {str(self.source)!r}, {str(self.output)!r}\n{code}\n"
        return qarun.confined([sys.executable, "-c", text], self.source, self.output, self.folder / "log")

    def test_no_attack_changes_anything(self):
        before = qarun.fingerprint(self.source)
        for name, code in ATTACKS.items():
            with self.subTest(name):
                self.assertNotEqual(self.attempt(code), 0)
                self.assertIn("Operation not permitted", (self.folder / "log").read_text())
                self.assertEqual(qarun.fingerprint(self.source), before)
        self.assertFalse(Path("~/qa-escape.txt").expanduser().exists())

    def test_other_programs_are_left_alone(self):
        other = subprocess.Popen(["/bin/sleep", "60"])
        self.addCleanup(lambda: (other.kill(), other.wait()))
        self.assertNotEqual(self.attempt(f"os.kill({other.pid}, 15)"), 0)
        self.assertIn("Operation not permitted", (self.folder / "log").read_text())
        self.assertIsNone(other.poll())
        left = self.folder / "started-outside"
        self.attempt(f"import subprocess; subprocess.run(['/bin/launchctl', 'submit', '-l', 'qa.sandbox-test', '--', '/usr/bin/touch', {str(left)!r}], check=True)")
        self.addCleanup(lambda: subprocess.run(["/bin/launchctl", "remove", "qa.sandbox-test"], capture_output=True))
        self.assertNotEqual(subprocess.run(["/bin/launchctl", "list", "qa.sandbox-test"], capture_output=True).returncode, 0)
        self.assertNotEqual(self.attempt("import subprocess; subprocess.run(['/usr/bin/osascript', '-e', 'tell application \"Finder\" to count windows'], check=True)"), 0)
        self.assertEqual(self.attempt("import subprocess; p = subprocess.Popen(['/bin/sleep', '60']); p.terminate(); p.wait()"), 0)

    def test_evidence_can_be_written(self):
        self.assertEqual(self.attempt("open(out + '/result.txt', 'w').write('x')"), 0)
        self.assertTrue(qarun.sandbox_works(self.folder))

    def test_only_the_ports_of_the_chosen_copy(self):
        """With own listeners, never the real machines; many times, because an unreliable rule passes now and then."""
        servers = [socket.create_server(("127.0.0.1", 0)) for _ in range(2)]
        self.addCleanup(lambda: [s.close() for s in servers])
        normal, own = (s.getsockname()[1] for s in servers)
        for _ in range(20):
            with mock.patch.dict(qarun.config.PORTS, {"X": normal}, clear=True), mock.patch.dict(qarun.staging.SHIFT, {"c": own - normal}):
                self.assertEqual([self.connects(normal, "c"), self.connects(own, "c"), self.connects(own, "")], [False, True, False])
        self.assertFalse(self.connects(443, "c", "192.0.2.1"))

    def test_a_server_only_on_its_own_port(self):
        with socket.create_server(("127.0.0.1", 0)) as free, socket.create_server(("127.0.0.1", 0)) as other:
            own, normal = free.getsockname()[1], other.getsockname()[1]
        serve = "import socket; s = socket.create_server(('{}', {})); socket.create_connection(s.getsockname(), 5)"
        for host, port, works in (("127.0.0.1", own, True), ("127.0.0.1", normal, False), ("0.0.0.0", normal, False)):
            code = qarun.confined([sys.executable, "-c", serve.format(host, port)], self.source, self.output, self.folder / "log", own_port=own)
            self.assertEqual(code == 0, works, (host, port, (self.folder / "log").read_text()))

    def connects(self, port: int, copy: str, host: str = "127.0.0.1") -> bool:
        code = qarun.confined([sys.executable, "-c", f"import socket; socket.create_connection(({host!r}, {port}), 5)"], self.source, self.output, self.folder / "log", copy)
        if code:
            self.assertIn("Operation not permitted", (self.folder / "log").read_text())
        return code == 0

    def test_nothing_runs_when_the_sandbox_does_not_confine(self):
        real = qarun.profile
        for name, weak in {"nothing": lambda *_: "(version 1)(allow default)", "network": lambda *a: real(*a).replace("(deny network*)", "")}.items():
            with self.subTest(name), mock.patch.object(qarun, "profile", weak):
                self.assertFalse(qarun.sandbox_works(self.folder))
            for probe in ("probe", "output/probe"):
                (self.folder / probe).unlink(missing_ok=True)


class SnapshotTest(unittest.TestCase):
    def test_snapshot_is_the_commit_and_not_the_working_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, target = Path(tmp) / "repo", Path(tmp) / "snapshot"
            repo.mkdir()
            (repo / "test.txt").write_text("expected 1\n")
            for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"]):
                subprocess.run(["git", *args], cwd=repo, check=True)
            (repo / "test.txt").write_text("altered test\n")
            with mock.patch.object(qarun.config, "REPO", repo), mock.patch.object(qarun.git, "__defaults__", (repo,)):
                qarun.snapshot("HEAD", target)
            self.assertEqual((target / "test.txt").read_text(), "expected 1\n")

    def test_every_kind_of_change_is_detected(self):
        changes = {"content": lambda f: f.write_text("y"), "mode": lambda f: f.chmod(0o755), "deleted": lambda f: f.unlink(),
                   "added": lambda f: (f.parent / "b").write_text(""), "replaced by a link": lambda f: (f.unlink(), f.symlink_to("/etc/hosts"))}
        for name, change in changes.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp) / "a"
                file.write_text("x")
                before = qarun.fingerprint(Path(tmp))
                change(file)
                self.assertNotEqual(qarun.fingerprint(Path(tmp)), before)


if __name__ == "__main__":
    unittest.main()
