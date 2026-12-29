"""Evaluation framework: metrics come from the agent's own report or are 'unavailable'; answer and count rules."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import evalmetrics, evaluate  # noqa: E402

U = evalmetrics.UNAVAILABLE


def stream(*events) -> str:
    return "\n".join(json.dumps(e) for e in events)


class ClaudeMetrics(unittest.TestCase):
    RESULT = {"type": "result", "subtype": "success", "session_id": "s1", "is_error": False, "num_turns": 7,
              "duration_ms": 1200, "duration_api_ms": 900, "total_cost_usd": 0.42,
              "usage": {"input_tokens": 10, "output_tokens": 20}, "modelUsage": {"model-a": {"outputTokens": 50}, "model-b": {"outputTokens": 5}},
              "permission_denials": [{}, {}]}

    def test_reported_values_are_kept(self):
        m = evalmetrics.claude_metrics(stream(self.RESULT))
        self.assertEqual((m["num_turns"], m["estimated_cost_usd"], m["models"], m["subtype"]),
                         (7, 0.42, ["model-a", "model-b"], "success"))
        self.assertEqual((m["tokens"]["output_tokens"], m["tokens"]["cache_read_input_tokens"], m["refused_calls"]),
                         (55, U, 2))

    def test_tool_and_subagent_calls_are_counted(self):
        call = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "a1", "name": "Agent", "input": {"subagent_type": "qa"}},
            {"type": "tool_use", "id": "r1", "name": "Read", "input": {}}]}}
        m = evalmetrics.claude_metrics(stream(call, call, self.RESULT))
        self.assertEqual((m["tool_calls"], m["subagent_calls"]), ({"Agent": 2, "Read": 2}, {"qa": 2}))

    def test_qa_report_comes_from_the_agent_result(self):
        call = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "a1", "name": "Agent", "input": {"subagent_type": "qa"}}]}}
        result = {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "a1", "content": [{"type": "text", "text": "PASS"}]}]}}
        self.assertEqual(evalmetrics.claude_metrics(stream(call, result, self.RESULT))["qa_agent_reports"], ["PASS"])

    def test_nothing_is_invented(self):
        m = evalmetrics.claude_metrics("not json")
        self.assertTrue(all(m[k] == U for k in ("estimated_cost_usd", "models", "tool_calls", "num_turns")))
        self.assertTrue(all(v == U for v in m["tokens"].values()))

    def test_actual_cost_is_never_claimed(self):
        self.assertEqual(evalmetrics.claude_metrics(stream(self.RESULT))["actual_cost_usd"], U)


class AnswerRules(unittest.TestCase):
    RULES = {"file": "ANSWER.md", "must_include": [r"alpha", r"beta-?gamma"],
             "must_cite": [{"path": "src/x.cbl", "lines": [10, 20]}]}

    def check(self, text):
        with tempfile.TemporaryDirectory() as d:
            if text is not None:
                (Path(d) / "ANSWER.md").write_text(text)
            return evalmetrics.check_answer(Path(d), self.RULES)

    def test_complete_answer_passes(self):
        self.assertTrue(self.check("Alpha and betagamma, see src/x.cbl:12")["passed"])

    def test_missing_file_fails(self):
        self.assertFalse(self.check(None)["passed"])

    def test_citation_must_be_inside_the_range(self):
        self.assertFalse(self.check("alpha beta-gamma src/x.cbl:30")["passed"])
        self.assertFalse(self.check("alpha beta-gamma src/x.cbl")["passed"])


class Counts(unittest.TestCase):
    def test_banktest_and_unittest_counts(self):
        self.assertEqual(evaluate.test_counts("9/11 cases pass  evidence: x"), [9, 11])
        self.assertEqual(evaluate.test_counts("Ran 71 tests in 1s\n\nFAILED (failures=2, errors=1)"), [68, 71])
        self.assertIsNone(evaluate.test_counts("nothing"))

    def test_fill_replaces_only_known_placeholders(self):
        self.assertEqual(evaluate.fill(["{task}/a", "{x} {prompt}"], {"task": "/t", "prompt": "p"}), ["/t/a", "{x} p"])


class BankDeletions(unittest.TestCase):
    def test_masters_and_history_count_work_files_do_not(self):
        text = ("IEF285I   HERC02.BANK.WORK.HIST                        DELETED       *--------0\n"
                "IEF285I   HERC02.BANK.HIST.G0001V00                    DELETED       *--------0\n"
                "IDC0550I ENTRY (C) HERC02.BANK.ACCTMAST DELETED\n"
                "IDC0551I **ENTRY HERC02.BANK.CUSTMAST NOT DELETED\n"
                "IEF285I   HERC02.BANK.SYSCTL                           KEPT          *--------0\n")
        self.assertEqual(evalmetrics.bank_deletions(text), ["HERC02.BANK.HIST.G0001V00", "HERC02.BANK.ACCTMAST"])


class MvsCpu(unittest.TestCase):
    def test_proc_steps_are_classified_by_program(self):
        with tempfile.TemporaryDirectory() as d:
            txt = Path(d) / "JOB.txt"
            txt.write_text("IEF374I STEP /COB     / STOP  26363.1412 CPU    0MIN 00.03SEC SRB\n"
                           "IEF374I STEP /LKED    / STOP  26363.1412 CPU    0MIN 00.01SEC SRB\n"
                           "IEF374I STEP /GO      / STOP  26363.1412 CPU    1MIN 02.50SEC SRB\n")
            txt.with_suffix(".json").write_text(json.dumps({"steps": [
                {"step": "CL", "proc": "COB", "program": "IKFCBL00"}, {"step": "CL", "proc": "LKED", "program": "IEWL"},
                {"step": "CL", "proc": "GO", "program": "PGM=*.DD"}]}))
            self.assertEqual(evalmetrics.mvs_cpu([txt]), {"compile": 0.03, "link": 0.01, "run": 62.5})


if __name__ == "__main__":
    unittest.main()
