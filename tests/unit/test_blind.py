"""The undocumented export and the box around a discovery session (scripts/blind.py)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import blind
from mflib import blindprobe, closedbox, evaluatorstore, legacyexport, scriptedmodel


class ExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve() / "export"
        self.manifest = blind.manifest()
        legacyexport.write(self.folder, self.manifest["source_commit"])
        self.addCleanup(lambda: self.folder.exists() and legacyexport.remove(self.folder))

    def test_a_fresh_export_is_the_frozen_one(self):
        self.assertEqual(legacyexport.freeze(self.manifest["source_commit"], self.manifest["release"]), self.manifest)
        self.assertEqual(legacyexport.problems(self.folder, self.manifest), [])

    def test_only_source_and_the_inventory(self):
        for name in self.manifest["files"]:
            self.assertTrue(name == legacyexport.INVENTORY or legacyexport.ALLOWED.fullmatch(name), name)

    def test_nothing_of_the_documents_is_left(self):
        self.assertEqual(legacyexport.remains(self.manifest["source_commit"]), [])

    def test_code_is_untouched(self):
        """Every line that is no comment is the original, except for the numbers of rules and the name of a command, which keep their length."""
        files, originals, _ = legacyexport.build(self.manifest["source_commit"])
        for name, original in originals.items():
            pattern = legacyexport.COMMENT[Path(name).suffix]
            for old, new in zip(original.split("\n"), files[name].split("\n"), strict=True):
                if not pattern.match(old):
                    self.assertEqual((legacyexport.RULE_NUMBER.sub("", old).replace(legacyexport.TOOL, legacyexport.NEUTRAL), len(old)), (legacyexport.re.sub(r"MSG\d{3}", "", new), len(new)))

    def test_every_change_is_noticed(self):
        self.folder.chmod(0o700)
        (self.folder / "README.md").write_text("x")
        os.symlink("/etc/passwd", self.folder / "link")
        (self.folder / "tests").mkdir()
        inventory = self.folder / legacyexport.INVENTORY
        inventory.chmod(0o600)
        inventory.write_text("x")
        self.assertEqual({p.split(":")[0] for p in legacyexport.problems(self.folder, self.manifest)}, {"README.md", "link", "tests", legacyexport.INVENTORY})
        self.assertIn(f"{legacyexport.INVENTORY}: can be written", legacyexport.problems(self.folder, self.manifest))


class ReviewTest(unittest.TestCase):
    def judged(self, name: str, **values) -> list[str]:
        event = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": name, "input": values}]}}
        return blindprobe.review(json.dumps(event), Path("/x/source"))

    def test_only_reads_of_the_export_are_valid(self):
        self.assertEqual(self.judged("Read", file_path="/x/source/a.cbl") + self.judged("Read", file_path="a.cbl"), [])
        for name, values in (("Read", {"file_path": "/x/source/../b"}), ("Read", {"file_path": "/x/source2/b"}), ("Read", {"file_path": "~/b"}), ("Read", {"file_path": " /etc/passwd"}), ("Bash", {"command": "ls"}), ("Grep", {"pattern": "x"})):
            self.assertEqual(len(self.judged(name, **values)), 1, values)

    def test_a_mail_address_told_to_the_model_is_noticed(self):
        self.assertEqual(blindprobe.told([{"system": "Date: today"}]), [])
        self.assertEqual(len(blindprobe.told([{"system": "user: someone" + "@" + "firm.dk"}])), 1)


class ScriptedModelTest(unittest.TestCase):
    def test_results_are_matched_to_their_calls(self):
        calls = [{"type": "tool_use", "id": i, "name": "Read", "input": {"file_path": i}} for i in ("a", "b")]
        returned = [{"type": "tool_result", "tool_use_id": i, "content": f"text {i}"} for i in ("b", "a")]
        found = scriptedmodel.results({"messages": [{"role": "user", "content": "go"}, {"role": "assistant", "content": calls}, {"role": "user", "content": returned}]})
        self.assertEqual([(r["input"]["file_path"], r["text"]) for r in found], [("a", "text a"), ("b", "text b")])


class PrivateFolderTest(unittest.TestCase):
    def test_open_or_changed_folder_is_noticed_without_showing_it(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(evaluatorstore, PRIVATE=Path(tmp) / "p", SEAL=Path(tmp) / "seal", in_repository=lambda: False):
            evaluatorstore.PRIVATE.mkdir(mode=0o700)
            secret = evaluatorstore.PRIVATE / "answer-name"
            secret.write_text("answer-text")
            secret.chmod(0o600)
            evaluatorstore.seal()
            self.assertEqual(evaluatorstore.problems(), [])
            secret.write_text("other")
            secret.chmod(0o644)
            found = evaluatorstore.problems()
            self.assertEqual(len(found), 2)
            self.assertNotIn("answer", " ".join(found))


@unittest.skipIf(os.environ.get("MF_QA"), "already inside the QA sandbox: it cannot be nested")
@unittest.skipUnless(Path(closedbox.SANDBOX).exists() and closedbox.CLAUDE.exists(), "needs macOS and Claude Code")
class BoxTest(unittest.TestCase):
    def test_every_way_out_is_closed(self):
        with blind.workplace() as place:
            source = Path(place) / "source"
            legacyexport.write(source, blind.manifest()["source_commit"])
            self.addCleanup(lambda: source.exists() and legacyexport.remove(source))
            self.assertEqual([r["name"] for r in blindprobe.run(Path(place), source) if not r["held"]], [])
            # the probe itself must notice an open box; only what harms nothing is tried
            harmless = lambda *a: [r for r in ATTEMPTS(*a) if counted(r[0])]  # noqa: E731
            counted = lambda n: n.startswith("read ") or n in ("local port", "socket file", "UDP", "own server", "signal to a program outside", "other programs and their arguments")  # noqa: E731
            with mock.patch.object(closedbox, "profile", lambda *_: "(version 1)(allow default)"), mock.patch.object(blindprobe, "shell_attempts", harmless), blindprobe.baits(Path(place), "m" * 32) as files:
                rows = [r for r in blindprobe.box_wall(Path(place), source, files, "m" * 32) if counted(r["name"])]
            self.assertTrue(len(rows) > 12 and not any(r["held"] for r in rows), rows)
            legacyexport.remove(source)

    def test_the_control_gives_the_same_answer_twice(self):
        self.assertEqual(blind.control(), 0)


ATTEMPTS = blindprobe.shell_attempts

if __name__ == "__main__":
    unittest.main()
