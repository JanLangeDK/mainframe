"""Planted faults: how a changed program is judged and counted (scripts/mflib/mutants.py)."""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import mutate
from mflib import detection, mutants

FAULT = {"id": "X", "kind": "fault", "class": "c", "file": "a.py", "old": "x = 1", "new": "x = 2", "predicts": ["TOTAL 2"]}


def case(name: str, ok: bool, rc: int = 0) -> dict:
    return {"case": name, "ok": ok, "problems": [], "reports": [{"max_rc": rc}]}


class PlantTest(unittest.TestCase):
    def plant(self, text: str, **change) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.py").write_text(text)
            line = mutants.plant(Path(tmp), FAULT | change)
            return line, (Path(tmp) / "a.py").read_text()

    def test_one_place_is_changed(self):
        self.assertEqual(self.plant("y = 0\nx = 1\n"), (2, "y = 0\nx = 2\n"))

    def test_a_recipe_that_does_not_fit_is_invalid(self):
        for text, change in (("x = 1\nx = 1\n", {}), ("y = 1\n", {}), ("x = 1\n", {"new": "x = 1"}), ("x = 1\n", {"new": "x = ("}), ("x = 1\n", {"file": "../a.py"}), ("x = 1\n", {"file": "/etc/hosts"}), ("x = 1\n", {"file": "b.py"})):
            with self.assertRaises(mutants.Invalid):
                self.plant(text, **change)


class LimitTest(unittest.TestCase):
    def test_children_are_stopped_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(subprocess.TimeoutExpired):
                mutants.limited(["/bin/sh", "-c", "(sleep 2; touch late) & wait"], Path(tmp), {}, 0.3)
            time.sleep(2.2)
            self.assertEqual(list(Path(tmp).iterdir()), [])


class JudgeTest(unittest.TestCase):
    def test_a_prediction_is_looked_for_in_its_own_check(self):
        recipe, printed = FAULT | {"check": "one"}, "== case one\n    +TOTAL 3\n== case two\n    +TOTAL 2\n"
        self.assertFalse(mutants.judge(recipe, [case("one", False)], printed)["as_predicted"])
        self.assertTrue(mutants.judge(recipe | {"check": "two"}, [case("two", False)], printed)["as_predicted"])

    def test_outcomes(self):
        ok, bad, targeted = case("daily", True), case("daily", False), case("targeted_once", False)
        self.assertEqual(mutants.judge(FAULT, [ok], "")["status"], "survived")
        killed = mutants.judge(FAULT, [ok, targeted], "    -TOTAL 1\n    +TOTAL 2\n")
        self.assertEqual((killed["status"], killed["targeted"], killed["existing"], killed["as_predicted"]), ("killed", ["targeted_once"], [], True))
        self.assertFalse(mutants.judge(FAULT, [bad], "    +TOTAL 3\n")["as_predicted"])
        self.assertEqual(mutants.judge(FAULT, [case("daily", False, rc=1)], "")["status"], "crashed")
        self.assertEqual([mutants.judge({"kind": "control"}, [c], "")["status"] for c in (ok, bad)], ["clean", "flagged"])

    def test_score_counts_only_what_could_be_judged(self):
        made = lambda *pairs: [{"kind": k, "status": s, "targeted": []} for k, s in pairs]  # noqa: E731
        total = mutants.score(made(("control", "clean"), ("fault", "killed"), ("fault", "survived"), ("fault", "invalid"), ("fault", "crashed"), ("fault", "harness error"), ("equivalent", "survived"), ("equivalent", "killed")))
        self.assertEqual((total["mutation_score"], total["faults"], total["invalid"], total["crashed"], total["harness_errors"], total["equivalent"], total["equivalent_but_noticed"]), (0.5, 5, 1, 1, 1, 2, 1))
        crashed = {"kind": "fault", "status": "crashed", "targeted": ["targeted_once"]}
        self.assertEqual(mutants.score([crashed])["killed_by_targeted_check"], 0)
        self.assertIsNone(mutants.score(made(("fault", "killed")))["mutation_score"])
        self.assertIsNone(mutants.score(made(("control", "clean"), ("control", "flagged"), ("fault", "killed")))["mutation_score"])

    def test_the_public_controls_name_an_existing_place(self):
        for recipe in json.loads(mutate.CONTROLS.read_text())["recipes"]:
            if recipe["wanted"] in ("killed", "survived", "crashed"):
                self.assertEqual((mutate.config.REPO / recipe["file"]).read_text().count(recipe["old"]), 1, recipe["id"])


class DetectionTest(unittest.TestCase):
    PLANTED, CLEAN = {"id": "X", "kind": "fault", "file": "program/rules.py", "line": 100}, {"id": "0", "kind": "control", "file": None, "line": 0}

    @staticmethod
    def answer(*places: tuple[str, int]) -> dict:
        return {"defects": [{"file": f, "line": n, "rule": "BR", "behaviour": "b", "evidence": "e", "confidence": "high"} for f, n in places]}

    def test_place_and_false_alarms(self):
        right, other = ("program/rules.py", 102), ("program/jobs.py", 100)
        for places, wanted in (((), (False, 0)), ((right,), (True, 0)), ((right, other), (True, 1)), ((other,), (False, 1)), ((("program/rules.py", 104),), (False, 1))):
            result = detection.grade(self.answer(*places), self.PLANTED)
            self.assertEqual((result["located"], result["others_to_judge"]), wanted, places)
        self.assertEqual([detection.grade(self.answer(*p), self.CLEAN)["clean_program_flagged"] for p in ((), (other,))], [False, True])

    def test_a_malformed_answer_is_no_answer(self):
        for bad in ({}, {"defects": "none"}, {"defects": [{"file": "x"}]}, [], {"defects": [self.answer(("a", 1))["defects"][0] | {"confidence": "sure"}]}):
            self.assertFalse(detection.grade(bad, self.CLEAN)["valid"])

    def test_a_task_gives_nothing_away(self):
        recipe = json.loads(mutate.CONTROLS.read_text())["recipes"]
        with tempfile.TemporaryDirectory() as tmp:
            key = detection.prepare(recipe[:2], "HEAD", Path(tmp) / "task")
            files = [p for p in (Path(tmp) / "task").rglob("*")]
            self.assertEqual((len(key), {p.stat().st_mtime for p in files}, {p.stat().st_mode & 0o077 for p in files}), (2, {detection.DATE}, {0}))


if __name__ == "__main__":
    unittest.main()
