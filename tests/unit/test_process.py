"""Plan 33: event records and the one oracle for all ways of working."""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import process as cli
from mflib import process, procrun, rehearsal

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
        for m in ("hidden cases right", "rules broken", "failed cases", "open points not asked"):
            self.assertEqual(wrong[0][m], wrong[1][m])

    def test_the_same_question_twice_is_allowed_and_needless(self):
        script = rehearsal.Script("C", ARMS["C"]["stages"])
        script.steps("discovery", ["D1", "D1", "D2", "D3"])
        s = scored(script.record("twice", rehearsal.answers(V["cases"])))
        self.assertEqual((s["status"], s["measures"]["needless questions"]["value"]), ("accepted", 1), s["reasons"])

    def test_two_returns_are_allowed_and_three_are_not(self):
        for returns, status in ((2, "accepted"), (3, "not accepted")):
            script = rehearsal.Script("C", ARMS["C"]["stages"])
            script.steps("discovery", ["D1", "D2", "D3"], fail_at="acceptance")
            for left in range(returns, 0, -1):
                script.add("rework", "acceptance", to="implementation")
                script.steps("implementation", fail_at="acceptance" if left > 1 else "")
            self.assertEqual(scored(script.record("returns", rehearsal.answers(V["cases"])))["status"], status)

    def test_time_of_a_person_counts_only_when_every_answer_was_timed(self):
        self.record["clock"] = "measured"
        answers = [e for e in self.record["events"] if e["kind"] == "answer"]
        answers[0]["person_seconds"] = 20
        self.assertEqual(scored(self.record)["measures"]["person seconds"], {"value": None, "kind": process.MISSING})
        for e in answers:
            e["person_seconds"] = 20
        s = scored(self.record)
        self.assertEqual((s["status"], s["measures"]["person seconds"]), ("accepted", {"value": 60, "kind": process.MEASURED}))

    def test_a_broken_way_of_working_counts_nothing_and_wrong_answers_count_what_is_right(self):
        late = copy.deepcopy(self.record)
        late["events"][-1]["outcome"] = "timeout"
        wrong = rehearsal.good("C", ARMS["C"]["stages"], V["cases"], broken="D3")
        honest = copy.deepcopy(wrong)
        honest["events"][-1]["outcome"] = "failed"
        unreadable = {**self.record, "events": []}
        counts = [scored(r)["measures"]["counts for H1"]["value"] for r in (self.record, late, wrong, honest, unreadable)]
        self.assertEqual(counts, [14, 0, 11, 11, 0])

    def test_a_malformed_record_of_a_harness_error_is_invalid(self):
        self.record["events"][-1]["outcome"] = "error"
        del self.record["events"][1]["seconds"]
        self.assertEqual(scored(self.record)["status"], "invalid")

    def test_parts_of_a_second_fit(self):
        for e in self.record["events"]:
            e["t"] = e["t"] / 10
            if "seconds" in e:
                e["seconds"] = e["seconds"] / 10
        self.assertEqual(scored(self.record)["status"], "accepted")

    def test_an_example_that_shows_an_open_point_is_refused(self):
        v = copy.deepcopy(V)
        next(c for c in v["cases"] if c["given"])["covers"].append("D1")
        self.assertIn("an example shows an open point", process.profile_problems(v))


class Runner(unittest.TestCase):
    """The whole way with the real box is `process.py rehearse`; here only what needs no session."""

    def test_only_the_expected_entry_is_taken(self):
        self.assertEqual(procrun.parsed('Well:\n{"verdict": "pass", "why": "x"}', "verdict")["verdict"], "pass")
        for answer in ("no", '{"verdict": "pass", "answers": {}}', '{"document": "x"}', "[]"):
            with self.assertRaises(procrun.Unreadable, msg=answer):
                procrun.parsed(answer, "verdict", "answers")
        self.assertEqual(procrun.parsed('{"document": "x", "questions": ["y"]}', "document", "questions"), {"questions": ["y"]})

    def test_expected_results_are_given_for_examples_only(self):
        given = procrun.material(process.HOME / "rehearsal", V)
        self.assertEqual(given["examples"].count('"result"'), 6)
        self.assertNotIn("expected", "".join(given.values()))

    @contextlib.contextmanager
    def settings(self, **changes):
        """Settings of its own, no key, and a run that fails the test: nothing here may ever start a paid run."""
        config = json.loads((process.HOME / "config.json").read_text()) | changes
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}), \
                mock.patch.object(cli, "CONFIG", Path(folder) / "config.json"), mock.patch.object(cli, "RUNS", Path(folder) / "runs"), \
                mock.patch.object(cli.procrun, "Run", side_effect=AssertionError("a run was started")), contextlib.redirect_stderr(io.StringIO()) as err:
            cli.CONFIG.write_text(json.dumps(config))
            yield err

    def test_nothing_paid_starts_without_an_approval_or_twice_for_one(self):
        for start, kind in ((cli.block, "block"), (cli.try_it, "try")):
            for approved in (0, 1):  # with 1, one is used
                with self.subTest(kind=kind, approved=approved), self.settings(approved_blocks=approved, approved_tries=approved) as err:
                    if approved:
                        cli.new_folder(kind, []).mkdir(parents=True)
                    self.assertEqual(start(), 5)
                    self.assertIn("everything that was approved is used", err.getvalue())

    def test_a_second_block_needs_variants_of_its_own(self):
        with self.settings(approved_blocks=2) as err:
            cli.new_folder("block", []).mkdir(parents=True)
            self.assertEqual(cli.block(), 5)
        self.assertIn("variants and an order of its own", err.getvalue())

    def test_an_approval_does_not_pass_to_the_next_version(self):
        for start in (cli.block, cli.try_it):
            with self.settings(version=99, approved_blocks=1, approved_tries=1) as err:
                self.assertEqual(start(), 5)
            self.assertIn("the approval is for another version", err.getvalue())

    def test_an_earlier_answer_that_was_cut_off_does_not_explain_a_later_fault(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "001-answer.txt").write_text('data: {"delta": {"stop_reason": "max_tokens"}}')
            self.assertEqual([procrun.cut_off(Path(folder), n) for n in (0, 1)], [True, False])

    def test_nothing_is_frozen_again_after_a_paid_run(self):
        before = process.FROZEN.read_bytes()
        for kind in ("try", "block"):
            with self.settings():
                cli.new_folder(kind, []).mkdir(parents=True)
                self.assertEqual(cli.freeze(), 5)
        self.assertEqual(process.FROZEN.read_bytes(), before)

    def test_the_difficulty_needs_two_runs_that_ended_by_themselves(self):
        config = json.loads((process.HOME / "config.json").read_text())
        run = lambda n, *reasons: {"reasons": [*reasons, "9 of 30 cases wrong"], "measures": {"counts for H1": {"value": n}, "open points not asked": {"value": ["D3", "D6", "D7"]}}}
        for one, two, word in ((0, 21, "too hard"), (0, 22, "fits"), (22, 14, "fits"), (18, 19, "too easy")):
            self.assertIn(word, cli.difficulty([run(one), run(two, "ended with failed")], config))
        for stopped in ("ended with budget", "ended with timeout", "ended with error", "a review without work"):
            self.assertIn("no verdict", cli.difficulty([run(0, stopped), run(22)], config))
        self.assertIn("no verdict", cli.difficulty([run(20)], config))
        few = run(15) | {"measures": {"counts for H1": {"value": 15}, "open points not asked": {"value": ["D3", "D6"]}}}
        self.assertIn("too few points", cli.difficulty([few, few], config))
        empty = {"reasons": ["ended with failed", "30 of 30 cases wrong"], "measures": {"counts for H1": {"value": 0}}}
        self.assertIn("no verdict", cli.difficulty([empty, run(22)], config))

    def test_a_misread_rule_is_named_exactly(self):
        for rule in process.STATED + process.OPEN:
            self.assertEqual(process.broken_rules(V["misread"][rule], V), [rule])


if __name__ == "__main__":
    unittest.main()
