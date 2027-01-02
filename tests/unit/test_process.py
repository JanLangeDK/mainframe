"""Plan 33: event records and the one oracle for all ways of working."""
import contextlib
import copy
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import process as cli
from mflib import process, rehearsal

V = process.variant(process.HOME / "rehearsal")
ARMS = process.arms()


def scored(record, arm="C"):
    return process.score(record, V, ARMS[arm])


class Controls(unittest.TestCase):
    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_a_changed_frozen_file_is_noticed(self):
        kept = process.checksums
        process.checksums = lambda: {**kept(), "evaluation/process/PROTOCOL.md": "other"}
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cli.control(), 2)
            self.assertIn("FAILED frozen files unchanged", out.getvalue())
        finally:
            process.checksums = kept


class Scores(unittest.TestCase):
    def setUp(self):
        self.record = rehearsal.good("C", ARMS["C"]["stages"], V["cases"])

    def test_nothing_simulated_looks_measured(self):
        kinds = {m: x["kind"] for m, x in scored(self.record)["measures"].items()}
        self.assertNotIn(process.MEASURED, kinds.values())
        self.assertEqual({kinds[m] for m in ("person seconds", "tokens", "cost USD")}, {process.MISSING})

    def test_a_measured_pair_compares_only_what_both_measured(self):
        one, two = copy.deepcopy(self.record), copy.deepcopy(self.record)
        one.update(clock="measured", tokens=100)
        two.update(clock="measured")
        both = process.comparable(scored(one), scored(two))
        self.assertIn("cycle seconds", both)
        self.assertNotIn("tokens", both)
        self.assertNotIn("person seconds", both)

    def test_an_error_of_the_harness_is_invalid_and_never_compared(self):
        broken = copy.deepcopy(self.record)
        broken["events"][-1]["outcome"] = "error"
        broken["clock"] = self.record["clock"] = "measured"
        self.assertEqual(scored(broken)["status"], "invalid")
        self.assertEqual(process.comparable(scored(broken), scored(self.record)), {})

    def test_the_same_wrong_answers_fail_in_both_arms_alike(self):
        wrong = [scored(rehearsal.good(a, ARMS[a]["stages"], V["cases"], broken="D2"), a)["measures"] for a in "BC"]
        for m in ("hidden cases right", "rules in failed cases", "open points not asked"):
            self.assertEqual(wrong[0][m], wrong[1][m])

    def test_an_example_that_shows_an_open_point_is_refused(self):
        v = copy.deepcopy(V)
        next(c for c in v["cases"] if c["given"])["covers"].append("D1")
        self.assertIn("an example shows an open point", process.profile_problems(v))


if __name__ == "__main__":
    unittest.main()
