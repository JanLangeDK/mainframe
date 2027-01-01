"""The matched variants differ only in what they are about (scripts/mflib/evalvariants.py): real Claude Code, scripted model."""
import copy
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import closedbox, evalagent, evalguard, evaluate, evalvariants  # noqa: E402

VARIANTS = evaluate.variants()


def call(id: str, name: str, **values) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": id, "name": name, "input": values}]}}


def answer(id: str, error: bool = False) -> dict:
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": id, "content": "x", "is_error": error}]}}


class Treatment(unittest.TestCase):
    def test_a_run_that_did_not_use_what_it_is_about_is_named(self):
        self.assertEqual(evalagent.treatment(VARIANTS["director-qa"], {"cobol-developer": 1}, {}), ["no qa was used"])
        self.assertEqual(evalagent.treatment(VARIANTS["director"], {"qa": 1}, {}), ["no subagent was used", "qa was called although it is switched off"])
        self.assertEqual(evalagent.treatment(VARIANTS["single-skills"], {}, {}), ["no skill was used"])
        self.assertEqual(evalagent.treatment(VARIANTS["single"], {}, {}), [])

    def test_only_calls_that_ran_count(self):
        events = [call("1", "Agent", subagent_type="qa"), answer("1", error=True), call("2", "Agent", subagent_type="qa"), call("3", "Skill", skill="test"), answer("3")]
        self.assertEqual(evalguard.carried_out(events), ({}, {"test": 1}))

    def test_what_cannot_run_is_refused_before_anything_starts(self):
        for task, variant in (("T11", "director-qa-other-model"), ("T06", "single-skills")):
            self.assertRaises(ValueError, evaluate.run, task, variant, "none")


@unittest.skipIf(os.environ.get("MF_QA") or not closedbox.CLAUDE.exists(), "needs Claude Code and a local port")
class RealProgram(unittest.TestCase):
    def test_the_grader_reads_its_batch_only(self):
        self.assertEqual(evalvariants.grader_probe(), [])

    def test_the_budget_reaches_claude(self):
        command = evalagent.command(VARIANTS["single"], evaluate.load_task("T11")[1], "m", evaluate.SANDBOXES / "x", "text", "1.50")
        self.assertEqual(command[command.index("--max-budget-usd") + 1], "1.50")

    def test_the_variants_differ_as_wanted(self):
        self.assertEqual({n: f["problems"] for n, f in evalvariants.probe().items() if f["problems"]}, {})

    def test_a_director_that_can_call_qa_is_found(self):
        wrong = copy.deepcopy({n: VARIANTS[n] for n in ("single", "director")})
        del wrong["director"]["denied_agents"]
        self.assertIn("works: ['helper', 'qa']", evalvariants.probe(wrong)["director"]["problems"][0])


if __name__ == "__main__":
    unittest.main()
