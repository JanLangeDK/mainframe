"""Scores, skill calls and blind grading of evaluation runs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from mflib import evalgrade, evalmetrics, evaluate

RUBRIC = {"version": 1, "criteria": {"cause": "", "proof": ""}}  # its own: sandboxes have no evaluation/
FULL = {"rubric_version": 1, "scores": dict.fromkeys(RUBRIC["criteria"], 2)}


def tool(name: str, **given) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": name, "input": given}]}}


class MeasuredTest(unittest.TestCase):
    def test_skill_calls_by_name(self):
        events = [tool("Skill", skill="test"), tool("Skill", skill="test"), tool("Read", file_path=".claude/skills/test/SKILL.md"), tool("Skill", skill="spool")]
        self.assertEqual(evalmetrics.skill_calls(events), {"test": 2, "spool": 1})
        self.assertEqual(evalmetrics.skill_calls([tool("Read")]), {})

    def test_score_counts_graded_checks_only(self):
        checks = [{"graded": True, "cases": [7, 18]}, {"cases": [5, 5]}, {"graded": True, "cases": None}]
        self.assertEqual(evaluate.score(checks), "7/18")
        self.assertEqual(evaluate.score([{"cases": [5, 5]}]), "-")


class GradeTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(evalgrade, "EVAL", self.folder))
        (self.folder / "rubric.json").write_text(json.dumps(RUBRIC))
        self.enterContext(mock.patch.object(evalgrade, "RUBRIC", self.folder / "rubric.json"))
        for name in ("run-single", "run-director"):
            (self.folder / name).mkdir()
            (self.folder / name / "diff.patch").write_text(name.split("-")[1][::-1])
            (self.folder / name / "run.json").write_text(json.dumps({"task": {"id": "T11"}, "variant": name, "checks": []}))
            (self.folder / name / "agent.stdout").write_text(json.dumps({"type": "result", "result": "done"}))

    def test_blind_folders_do_not_name_the_variant(self):
        out = evalgrade.blind(["run-single", "run-director"], self.folder / "blind")
        self.assertEqual(sorted(json.loads((self.folder / "blind-key.json").read_text()).values()), ["run-director", "run-single"])
        self.assertEqual({p.name for p in out.iterdir()}, {"A", "B"})
        for file in out.glob("?/*"):
            self.assertNotRegex(file.read_text(), "single|director")

    def test_only_complete_grades_count_and_only_once(self):
        for wrong in ({}, FULL | {"rubric_version": 0}, FULL | {"scores": FULL["scores"] | {"cause": 3}}, FULL | {"scores": FULL["scores"] | {"style": 1}},
                      FULL | {"extra_findings": [{"claim": "x", "confirmed": True}]}):
            with self.assertRaises(ValueError):
                evalgrade.record("run-single", wrong)
        self.assertEqual(evalgrade.summary("run-single"), "-")
        evalgrade.record("run-single", FULL | {"extra_findings": [{"claim": "x", "confirmed": True, "evidence": "a.cs:1"}, {"claim": "y", "confirmed": False}]})
        self.assertEqual(evalgrade.summary("run-single"), "4/4 +1")
        with self.assertRaises(FileExistsError):
            evalgrade.record("run-single", FULL)


if __name__ == "__main__":
    unittest.main()
