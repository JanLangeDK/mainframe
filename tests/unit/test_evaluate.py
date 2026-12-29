"""Evaluation framework: metrics are taken from the agent's own report or recorded as unavailable; answer rules."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import evaluate  # noqa: E402


class ClaudeMetrics(unittest.TestCase):
    def test_reported_values_are_kept(self):
        out = json.dumps({"session_id": "s1", "is_error": False, "num_turns": 7, "duration_ms": 1200,
                          "duration_api_ms": 900, "total_cost_usd": 0.42,
                          "usage": {"input_tokens": 10, "output_tokens": 20},
                          "modelUsage": {"claude-opus-5-5": {}}})
        m = evaluate.claude_metrics(out)
        self.assertEqual((m["num_turns"], m["estimated_cost_usd"], m["models"]), (7, 0.42, ["claude-opus-5-5"]))
        self.assertEqual(m["tokens"]["output_tokens"], 20)
        self.assertEqual(m["tokens"]["cache_read_input_tokens"], evaluate.UNAVAILABLE)

    def test_nothing_is_invented(self):
        m = evaluate.claude_metrics("not json")
        self.assertEqual(m["estimated_cost_usd"], evaluate.UNAVAILABLE)
        self.assertEqual(m["models"], evaluate.UNAVAILABLE)
        self.assertTrue(all(v == evaluate.UNAVAILABLE for v in m["tokens"].values()))

    def test_actual_cost_is_never_claimed(self):
        self.assertEqual(evaluate.claude_metrics(json.dumps({"total_cost_usd": 1.0}))["actual_cost_usd"],
                         evaluate.UNAVAILABLE)


class AnswerRules(unittest.TestCase):
    RULES = {"file": "ANSWER.md", "must_include": ["IKF111I", "re-?read"], "must_cite": ["banking/cobol/BKPOST.cbl"]}

    def check(self, text):
        with tempfile.TemporaryDirectory() as d:
            if text is not None:
                (Path(d) / "ANSWER.md").write_text(text)
            return evaluate.check_answer(Path(d), self.RULES)

    def test_complete_answer_passes(self):
        self.assertTrue(self.check("IKF111I: re-read before REWRITE, banking/cobol/BKPOST.cbl:139")["passed"])

    def test_missing_file_fails(self):
        self.assertFalse(self.check(None)["passed"])

    def test_citation_needs_a_line_number(self):
        r = self.check("IKF111I, reread, see banking/cobol/BKPOST.cbl")
        self.assertEqual((r["passed"], r["uncited"]), (False, ["banking/cobol/BKPOST.cbl"]))


if __name__ == "__main__":
    unittest.main()
