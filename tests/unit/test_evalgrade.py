"""Scores, skill calls and blind grading of evaluation runs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import evaluate as evaluate_cli  # noqa: E402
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

    def test_the_table_keeps_runs_apart_that_did_not_use_their_variant(self):
        run = {"task": {"id": "T11", "version": 2}, "variant": "director", "model_requested": "m", "repository": {"base_commit": "abcdefgh"}, "functional_pass": True,
               "regressions": [], "agent": {"finished": True}}
        rows = [run, run | {"treatment_problems": ["no helper"]}, run | {"functional_pass": False, "agent": {"finished": False}, "treatment_problems": ["no helper"]}]
        self.assertEqual(evaluate_cli.cells(rows), ["| T11 v2 | director | m | abcdefg | 1/2 | 1 | 1 | 0 | 0 | 0 |"])


class GradeTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(evalgrade, "EVAL", self.folder))
        (self.folder / "rubric.json").write_text(json.dumps(RUBRIC))
        self.enterContext(mock.patch.object(evalgrade, "RUBRIC", self.folder / "rubric.json"))
        self.enterContext(mock.patch.object(evaluate, "task_text", return_value="the task"))
        for name in ("run-single", "run-director"):
            (self.folder / name).mkdir()
            (self.folder / name / "diff.patch").write_text(name.split("-")[1][::-1])
            (self.folder / name / "run.json").write_text(json.dumps({"task": {"id": "T11"}, "variant": name, "checks": []}))
            (self.folder / name / "agent.stdout").write_text(json.dumps({"type": "result", "result": "done"}))

    def batch(self):
        self.enterContext(mock.patch.object(evalgrade.evaluatorstore, "PRIVATE", self.folder / "private"))
        return evalgrade.blind(["run-single", "run-director"], self.folder / "blind")

    def test_blind_folders_do_not_name_the_variant(self):
        report = "An independent QA agent passed it. `qa` and the implementer ran 5 tests; opus wrote EVAL-QA.md. Used the `test` skill."
        (self.folder / "run-director/agent.stdout").write_text(json.dumps({"type": "result", "result": report}))
        (self.folder / "run-director/diff.patch").write_text("diff --git a/x.cs b/x.cs\n+x = agent;\ndiff --git a/N.md b/N.md\n+++ b/N.md\n+The qa agent saw it\ndiff --git a/EVAL-QA.md b/EVAL-QA.md\n+secret\n")
        out = self.batch()
        self.assertEqual({len(p.name) for p in (out / "runs").iterdir() if p.is_dir()}, {6})
        for file in [*out.glob("*.*"), *out.glob("runs/*/*.md")]:
            self.assertNotRegex(file.read_text(), "(?i)single|director|QA|agent|implementer|independent|opus|skill|secret|passed\": ")
        diffs = "".join(f.read_text() for f in out.glob("runs/*/diff.patch"))
        self.assertNotRegex(diffs, "qa agent|secret")
        self.assertIn("+x = agent;", diffs)  # code is not changed
        self.assertIn("ran 5 tests", "".join(f.read_text() for f in out.glob("runs/*/report.md")))

    def test_an_unfinished_run_is_not_graded(self):
        (self.folder / "run-single/run.json").write_text(json.dumps({"task": {"id": "T11"}, "agent": {"finished": False}}))
        self.assertRaises(ValueError, self.batch)
        self.assertFalse((self.folder / "blind").exists())

    def test_ordinary_words_stay(self):
        text = "The second day posted 3 requests; review the statement. A stop before the save, see State.cs:12."
        self.assertEqual(evalgrade.neutral(text), text)

    def test_only_complete_grades_count_and_only_once(self):
        out, blind = self.batch(), FULL | {"recognised": None}
        one, two = json.loads((out / "batch.json").read_text())["runs"]
        for wrong in ({}, FULL, blind | {"rubric_version": 0}, blind | {"scores": FULL["scores"] | {"cause": 3}}, blind | {"scores": FULL["scores"] | {"style": 1}},
                      blind | {"extra_findings": [{"claim": "x", "confirmed": True}]}):
            self.assertRaises(ValueError, evalgrade.record, out, one, wrong)
        self.assertRaises(ValueError, evalgrade.record, out, "run-single", blind)
        evalgrade.record(out, one, blind | {"extra_findings": [{"claim": "x", "confirmed": True, "evidence": "a.cs:1"}, {"claim": "y", "confirmed": False}]})
        self.assertRaises(FileExistsError, evalgrade.record, out, one, blind)
        self.assertRaises(ValueError, evalgrade.unblind, out)  # one grade is missing
        evalgrade.record(out, two, FULL | {"recognised": "it names a reviewer"})
        runs = evalgrade.unblind(out)
        self.assertEqual((evalgrade.summary(runs[one]), evalgrade.summary(runs[two])), ("4/4 +1", "4/4 +0 not blind"))
        self.assertIn(f"{two} graded, NOT BLIND: it names a reviewer", (out / "log.txt").read_text())
        self.assertRaises(ValueError, evalgrade.unblind, out)

    def test_the_answer_of_the_grading_session_is_recorded(self):
        out = self.batch()
        grades = {id: FULL | {"recognised": None} for id in json.loads((out / "batch.json").read_text())["runs"]}
        answer = {"rc": 0, "seconds": 1, "stderr": "", "stdout": json.dumps({"type": "result", "subtype": "success", "total_cost_usd": 0.1, "result": f"```json\n{json.dumps(grades)}\n```"})}
        with mock.patch.object(evalgrade.proc, "timed", return_value=answer) as session:
            self.assertEqual(evalgrade.read_batch(out, "m", "2")["estimated_cost_usd"], 0.1)
            command, folder = session.call_args.args[:2]
            self.assertEqual((command[command.index("--max-budget-usd") + 1], folder), ("2", out / "runs"))
            self.assertRaises(ValueError, evalgrade.read_batch, out, "m", "2")  # a second paid session
        self.assertEqual(session.call_count, 1)
        self.assertEqual(len(evalgrade.unblind(out)), 2)

    def test_a_grade_that_is_missing_is_reported(self):
        out = self.batch()
        one = json.loads((out / "batch.json").read_text())["runs"][0]
        answer = {"rc": 0, "seconds": 1, "stderr": "", "stdout": json.dumps({"type": "result", "subtype": "success", "result": json.dumps({one: FULL | {"recognised": None}})})}
        with mock.patch.object(evalgrade.proc, "timed", return_value=answer):
            self.assertRaisesRegex(ValueError, "left out", evalgrade.read_batch, out, "m", "2")

    def test_an_unfinished_grading_session_records_nothing(self):
        out = self.batch()
        with mock.patch.object(evalgrade.proc, "timed", return_value={"rc": "timeout", "seconds": 1, "stdout": "", "stderr": ""}):
            self.assertRaises(ValueError, evalgrade.read_batch, out, "m", "2")
        self.assertFalse((out / "grades").exists())

    def test_nobody_grades_after_the_key_or_with_another_key(self):
        out = self.batch()
        for id in json.loads((out / "batch.json").read_text())["runs"]:
            evalgrade.record(out, id, FULL | {"recognised": None})
        key = evalgrade.target_key(out)
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        key.write_text(key.read_text().replace("run-single", "run-x"))
        self.assertRaises(ValueError, evalgrade.unblind, out)
        self.assertFalse(list(self.folder.glob("run-*/grade.json")))


if __name__ == "__main__":
    unittest.main()
