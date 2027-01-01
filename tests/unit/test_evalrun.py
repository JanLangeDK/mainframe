"""Isolation of evaluation runs: sandbox export, check tree, environment, permissions, process timeouts, guards."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import config, evalagent, evalmetrics, evaltree, evaluate, inflight, lock, proc  # noqa: E402

VARIANT = {"tools": ["Agent"], "instruction": "x"}


class TempDir(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name).resolve()


class Trees(TempDir):
    """A small repository stands in for the lab."""

    def setUp(self):
        super().setUp()
        self.repo, self.box, self.checks = self.dir / "repo", self.dir / "box", self.dir / "checks"
        for f in ("evaluation/tasks/oracle.py", "scripts/check.py", "src/a.txt", "src/old.txt", ".gitignore", "docs/H.md"):
            (self.repo / f).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / f).write_text("*.pyc\n" if f == ".gitignore" else f)
        (self.repo / "docs/H.md").write_text("## Phase F\nkeep\n## Phase G (x)\noracle\n### more\n## Open\nkeep\n- Phase G: oracle\n  oracle\n- **D-021 oracle** x\n- keep\n")
        base = evaltree.commit_all(self.repo, "base")[0]
        with mock.patch.object(config, "REPO", self.repo):
            evaltree.export(base, self.box)
        self.tree_id = evaltree.commit_all(self.box, "start")[1]
        evaltree.git("archive", "-o", str(self.dir / "start.tar"), "HEAD", cwd=self.box)

    def compare(self):
        self.assertEqual(evaltree.clean_copy(self.dir / "start.tar", self.checks), self.tree_id)
        return evaltree.changes(self.box, self.checks)

    def test_export_has_no_task_data_and_no_history(self):
        self.assertFalse((self.box / "evaluation").exists())
        self.assertNotIn("oracle", (self.box / "docs/H.md").read_text())
        self.assertEqual((self.box / "docs/H.md").read_text().count("keep"), 3)
        self.assertEqual(evaltree.git("rev-list", "--all", "--count", cwd=self.box), "1")

    def test_only_allowed_changes_reach_the_check_tree(self):
        (self.box / "src/a.txt").write_text("solution")
        (self.box / "src/old.txt").unlink()
        (self.box / "scripts/check.py").write_text("tampered")
        (self.box / "scripts/check.pyc").write_text("ignored file")
        (self.box / "src/link").symlink_to("/etc/hosts")
        (self.box / ".git/info/exclude").write_text("*\n")
        (self.box / "scratch").mkdir()
        (self.box / "scratch/x").write_text("mine")
        files, diff = self.compare()
        self.assertEqual(files, ["scripts/check.py", "src/a.txt", "src/link", "src/old.txt"])
        self.assertIn("+solution", diff)
        good, other = evaltree.split_changes(self.box, files, ["src/"])
        self.assertEqual((good, other), (["src/a.txt", "src/old.txt"], ["scripts/check.py", "src/link"]))
        evaltree.overlay(self.box, self.checks, good)
        self.assertEqual((self.checks / "src/a.txt").read_text(), "solution")
        self.assertEqual((self.checks / "scripts/check.py").read_text(), "scripts/check.py")
        for gone in ("src/old.txt", "src/link", "scripts/check.pyc", "scratch"):
            self.assertFalse(os.path.lexists(self.checks / gone), gone)


class Agent(TempDir):
    def test_environment_is_an_allowlist(self):
        repo = self.dir / "repo"
        outer = {"HOME": "/h", "USER": "u", "PATH": f"{repo}/.venv/bin:/usr/bin", "MF_HOME": "/m", "VIRTUAL_ENV": f"{repo}/.venv",
                 "CLAUDE_PROJECT_DIR": str(repo), "ANTHROPIC_API_KEY": "k", "EVAL_BASE": "b"}
        with mock.patch.dict(os.environ, outer, clear=True):
            env = evalagent.agent_env(evalagent.base_env(repo), "model-a", self.dir / "box", {})
        self.assertEqual({k: v for k, v in env.items() if not k.startswith(("CLAUDE_CODE_", "BASH_"))},
                         {"HOME": "/h", "USER": "u", "PATH": "/usr/bin", "MF_HOME": "/m", "MF_CONFINE": str(self.dir / "box")})
        self.assertEqual(env["CLAUDE_CODE_SUBAGENT_MODEL"], "model-a")

    def test_the_agent_is_told_the_limits_that_are_enforced(self):
        for task, whole, one in (({}, 60, 10), ({"mvs": True}, 60, 50), ({"agent_timeout": 300}, 5, 5)):
            text = evalagent.prompt("Do it.", {"allowed_changes": [], **task})
            self.assertIn(f"has {whole} minutes", text)
            self.assertIn(f"stopped after {one} minutes", text)
            env = evalagent.agent_env({}, "m", self.dir, task)
            self.assertEqual({env["BASH_DEFAULT_TIMEOUT_MS"], env["BASH_MAX_TIMEOUT_MS"]}, {str(one * 60_000)})

    def test_mvs_tools_only_for_mvs_tasks(self):
        text = {mvs: " ".join(evalagent.command(VARIANT, {"mvs": mvs}, "m", self.dir / "box", "p")) for mvs in (True, False)}
        self.assertIn("bank.py build", text[True])
        for tool in ("bank.py", "compile.py", "datasets.py"):
            self.assertNotIn(tool, text[False])
        for tool in ("submit.py", "spool.py", "unittest", "bank.py run", "bank.py reset"):
            self.assertNotIn(tool, text[True])

    def test_siblings_are_denied_and_the_sandbox_is_not(self):
        (self.dir / "box").mkdir(), (self.dir / "other").mkdir()
        rules = evalagent.denied(self.dir / "box")
        self.assertIn(f"Read(/{self.dir}/other/**)", rules)
        self.assertNotIn(f"Read(/{self.dir}/box/**)", rules)
        self.assertIn("Edit(./scripts/**)", rules)


class Tools(TempDir):
    def test_paths_outside_the_sandbox_are_refused_for_agents_only(self):
        self.assertEqual(config.sandbox_path("A=/etc/hosts"), "A=/etc/hosts")
        with mock.patch.dict(os.environ, {"MF_CONFINE": str(self.dir)}):
            self.assertEqual(config.sandbox_path(f"A={self.dir}/x"), f"A={self.dir}/x")
            for bad in ("/etc/hosts", "A=/etc/hosts", "../../../../../../../../etc/hosts"):
                self.assertRaises(ValueError, config.sandbox_path, bad)

    def test_experiment_guard_takes_the_lock_outside_an_experiment_only(self):
        with mock.patch.object(config, "EXPERIMENT_LOCK", self.dir / "e.lock"), \
                lock.mainframe_lock(path=self.dir / "e.lock"):
            with mock.patch.dict(os.environ, {"MF_EXPERIMENT": "run"}), lock.experiment_guard(timeout=0):
                pass
            with mock.patch.dict(os.environ, {"MF_EXPERIMENT": ""}), self.assertRaises(lock.LockTimeout):
                with lock.experiment_guard(timeout=0):
                    pass

    def test_bases_without_the_guards_are_refused(self):
        with mock.patch.object(evaluate, "git", return_value="def experiment_guard"), self.assertRaises(RuntimeError):
            evaluate.require_guards("0" * 40)
        with mock.patch.object(evaluate, "git", return_value="experiment_guard sandbox_path"):
            evaluate.require_guards("0" * 40)


class Failures(TempDir):
    def run_failing(self, error):
        """A run whose execution and teardown both fail: run.json must still tell."""
        with mock.patch.object(evaluate, "OUT", self.dir), mock.patch.object(config, "IS_NORMAL", False), mock.patch.object(evaluate, "SANDBOXES", self.dir / "s"), \
                mock.patch.object(config, "EXPERIMENT_LOCK", self.dir / "e.lock"), \
                mock.patch.object(inflight, "FILE", self.dir / "inflight.json"), \
                mock.patch.object(evaluate, "require_guards"), mock.patch.object(evaluate, "export", side_effect=error), \
                mock.patch.object(evaluate, "variants", return_value={"noop": {"kind": "control"}}), \
                mock.patch.object(evaluate, "load_task", return_value=(self.dir / "t", {
                    "id": "T0", "version": 1, "title": "t", "mvs": True})):
            return json.loads((evaluate.run("T0", "noop", "none") / "run.json").read_text())

    def test_run_json_is_written_when_everything_fails(self):
        r = self.run_failing(OSError("disk"))
        self.assertEqual((r["error"], r["teardown"]["rc"]), ("OSError: disk", "error"))

    def test_agent_failures_are_not_results(self):
        def failure(rc, **result):
            stdout = json.dumps({"type": "result", **result}) if result else ""
            return evalmetrics.agent_failure({"rc": rc, "stdout": stdout})
        self.assertIn("without a result", failure(1))
        self.assertIn("login", failure(1, subtype="success", is_error=True, result="Please run /login"))
        self.assertIsNone(failure(1, subtype="error_max_budget_usd", is_error=True))
        self.assertIsNone(failure("timeout"))
        self.assertIsNone(failure(0, subtype="success", is_error=False))


class Unfinished(unittest.TestCase):
    def test_good_code_of_an_unfinished_run_does_not_pass(self):
        good = [{"name": "a", "kind": "functional", "passed": True}]
        self.assertTrue(evaluate.verdict(good, [], True)["functional_pass"])
        self.assertFalse(evaluate.verdict(good, [], False)["functional_pass"])
        self.assertTrue(evaluate.verdict(good, [], False)["checks_pass"])

    def test_what_counts_as_finished(self):
        def finished(rc, **result):
            return evalmetrics.finished({"rc": rc, "stdout": json.dumps({"type": "result", **result}) if result else ""})
        self.assertTrue(finished(0) and finished(0, subtype="success"))
        self.assertFalse(finished("timeout") or finished(1) or finished(0, subtype="error_max_budget_usd"))


class Timeout(TempDir):
    @unittest.skipIf(os.environ.get("MF_QA"), "needs lsof and ps, which the QA sandbox refuses")
    def test_a_process_that_left_its_parents_is_ended(self):
        child = "import os,time; os.setsid(); open('pid', 'w').write(str(os.getpid())); time.sleep(60)"
        parent = f"import os,subprocess,sys,time; subprocess.Popen([sys.executable, '-c', {child!r}])\nwhile not os.path.exists('pid'): time.sleep(.05)"
        self.assertEqual(proc.timed([sys.executable, "-c", parent], self.dir, timeout=10)["rc"], 0)
        time.sleep(0.2)
        self.assertEqual(proc.kill_inside(self.dir), 1)
        time.sleep(0.2)
        self.assertRaises(ProcessLookupError, os.kill, int((self.dir / "pid").read_text()), 0)

    @unittest.skipIf(os.environ.get("MF_QA"), "needs ps, which is setuid: the QA sandbox refuses it")
    def test_every_descendant_ends(self):
        """The grandchild has its own session and keeps stdout open: killpg + communicate would hang on it."""
        child = "import os,time; os.setsid(); open('pid', 'w').write(str(os.getpid())); print('up', flush=True); time.sleep(60)"
        parent = f"import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(60)"
        start = time.monotonic()
        r = proc.timed([sys.executable, "-c", parent], self.dir, timeout=2)
        self.assertEqual((r["rc"], r["stdout"]), ("timeout", "up\n"))
        self.assertLess(time.monotonic() - start, 10)
        time.sleep(0.2)
        self.assertRaises(ProcessLookupError, os.kill, int((self.dir / "pid").read_text()), 0)

    def test_missing_program(self):
        self.assertEqual(proc.timed(["no-such-program"], self.dir)["rc"], "not-found")


if __name__ == "__main__":
    unittest.main()
