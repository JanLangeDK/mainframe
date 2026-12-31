"""Scoring of a mapped discovery answer (scripts/score.py) against controls written from the rubric alone."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import score
from mflib import scoring

DATA = json.loads(score.CONTROLS.read_text())
ATOMS = DATA["atoms"]


class ScoreTest(unittest.TestCase):
    def test_controls(self):
        for case in DATA["cases"]:
            with self.subTest(case["name"]):
                self.assertEqual(scoring.problems(case["map"], case["answer"], ATOMS), [])
                result = scoring.score(case["map"], case["answer"], ATOMS)
                for name, value in case["expected"].items():
                    section, number = name.split(".")
                    self.assertTrue(score.same(result[section][number], value), f"{name}: {result[section][number]}, expected {value}")

    def test_a_faulty_map_is_refused(self):
        case = next(c for c in DATA["cases"] if len(c["map"]["claims"]) > 1 and c["map"]["questions"])
        faults = {"rule left out": lambda m: m["claims"].pop(0) and m["claims"].clear(), "verdict without atom": lambda m: m["claims"][0].update(verdict="correct", atom=None),
                  "unknown atom": lambda m: m["claims"][0].update(atom="?"), "no reason": lambda m: m["claims"][0].update(why=""), "unknown rule": lambda m: m["claims"][0].update(rule="?"),
                  "question left out": lambda m: m["questions"].pop(), "unknown verdict": lambda m: m["questions"][0].update(verdict="good")}
        for name, fault in faults.items():
            with self.subTest(name):
                changed = copy.deepcopy(case["map"])
                fault(changed)
                self.assertNotEqual(scoring.problems(changed, case["answer"], ATOMS), [])


if __name__ == "__main__":
    unittest.main()
