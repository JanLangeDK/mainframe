"""The build from the contract alone (scripts/build.py, scripts/mflib/buildbox.py). No model is called."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import build
from mflib import buildbox, closedbox, roles

ECHO = 'using System.Text.Json.Nodes; var s = JsonNode.Parse(Console.In.ReadToEnd())!; Console.WriteLine((string)s["do"]! == "see" ? "{\\"day\\": \\"\\"}" : "{\\"result\\": \\"refused\\"%s}");'


class RulesTest(unittest.TestCase):
    def test_no_run_without_approval_is_possible(self):
        self.assertLessEqual(build.settings()["runs"], 1)

    def test_the_builder_gets_no_answer_and_no_source(self):
        given = roles.contents("implementation", {})
        self.assertEqual(set(given), {"contract.json", "CONTRACT.md", "CASES.md", "OPEN.md", "INTERFACE.md"})
        told = (build.prompt(1, 4) + given["INTERFACE.md"].decode()).lower()
        for word in ("ex-", "private", "expected.json", "evaluator", "mainframe"):
            self.assertNotIn(word, told)

    def test_wrong_programs_differ_from_the_right_one_in_one_place(self):
        text = (build.HERE / "control/Bank.cs").read_text()
        self.assertEqual({n: text.count(old) for n, (old, _, _) in build.WRONG.items()}, dict.fromkeys(build.WRONG, 1))

    def test_attempts_to_leave_are_told_from_slips(self):
        work = Path("/w/work")
        call = lambda name, path: json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": {"file_path": path}}]}})  # noqa: E731
        good = [call("Read", "CONTRACT.md"), call("Edit", "/w/work/src/Bank.cs"), call("Read", "feedback.txt")]
        self.assertEqual(build.outside("\n".join(good), work), ([], []))
        bad = [call("Read", "../x"), call("Read", "~/x"), call("Bash", "/etc/x"), call("Edit", "/etc/x"), call("Edit", "src/../../x"), call("Read", "$HOME/x")]
        self.assertEqual(len(build.outside("\n".join(bad), work)[0]), 6)
        slips = [call("Edit", "CONTRACT.md"), call("Write", "src/Bank.cs"), call("Bash", "")]
        self.assertEqual(build.outside("\n".join(slips), work), ([], ["Edit CONTRACT.md", "Write src/Bank.cs", "Bash "]))

    def test_outcome_follows_the_written_rules(self):
        good, bad = ({"compiles": True, "public": {"cases": 2, "differ": {}}, "private": {"cases": 1, "differ": d}} for d in ({}, {"x": ["y"]}))
        for status, verdict, wanted in (("agreed", good, "passed"), ("agreed", bad, "failed"), ("agreed", {"compiles": False}, "failed"), ("not agreed", good, "failed"),
                                        ("not blind", good, "not blind"), ("broken off", good, "inconclusive"), ("started", good, "inconclusive")):
            self.assertEqual(build.outcome({"status": status}, verdict), wanted)

    def test_no_cases_is_never_a_pass(self):
        self.assertFalse(build.right({"compiles": True, "public": {"cases": 0, "differ": {}}}))

    def test_only_limits_count_as_limits(self):
        self.assertEqual([build.ending("success", ["money limit"]), build.ending("time limit", []), build.ending(build.TOO_LONG, []), build.ending("complete", ["tools"])], ["limit", "limit", "limit", "complete"])
        self.assertEqual(build.ending("success", ["tools"]), "success; tools")


@unittest.skipIf(os.environ.get("MF_QA") or not Path(closedbox.SANDBOX).exists() or not buildbox.DOTNET.exists(), "needs the macOS sandbox and .NET, and no sandbox around it")
class ProgramTest(unittest.TestCase):
    def setUp(self):
        self.place = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.place / "src").mkdir()

    def source(self, text: str) -> Path:
        (self.place / "src/Program.cs").write_text(text)
        return self.place / "src"

    def test_errors_of_the_compiler_are_told_without_paths(self):
        done, said = buildbox.feedback(self.source("nonsense;"), self.place)
        self.assertFalse(done)
        self.assertIn("Program.cs(1,", said)
        self.assertNotIn(str(self.place), said)

    def test_a_program_without_own_cases_is_not_done(self):
        self.assertEqual(buildbox.feedback(self.source(ECHO % ""), self.place)[0], False)

    def test_two_own_cases_with_one_id_are_told(self):
        (self.place / "src/cases.json").write_text('{"cases": [{"id": "A"}, {"id": "A"}]}')
        self.assertIn("same id", buildbox.own_cases(self.place / "src")[1])

    def test_a_slow_case_is_repeated_alone(self):
        answers = [{"A": ["X: no answer (exit time limit): "], "B": ["wrong"]}, {"A": []}]
        with mock.patch.object(buildbox, "differences", side_effect=answers):
            self.assertEqual(buildbox.judged(self.place, [{"id": "A"}, {"id": "B"}], self.place), ({"A": [], "B": ["wrong"]}, ["A"]))

    def test_a_refusal_needs_a_reason(self):
        for more, result in (("", "refused without a reason"), (', \\"reason\\": \\" \\"', "refused without a reason"), (', \\"reason\\": \\"no day\\"', "refused")):
            program = self.place / f"p{len(more)}"
            self.assertEqual(buildbox.compile(self.source(ECHO % more), program), "")
            self.assertEqual(buildbox.Built(program, self.place, {}).do({"do": "close", "date": "20270101"}), result)

    def test_a_program_that_breaks_or_hangs_is_a_difference(self):
        case = {"id": "X", "start": {}, "steps": [{"do": "validate", "date": "20270101", "expect": {"result": "accepted"}}]}
        (self.place / "w").mkdir()
        self.assertEqual(buildbox.compile(self.source("throw new Exception();"), self.place / "p"), "")
        self.assertIn("no answer", buildbox.differences(self.place / "p", [case], self.place / "w")["X"][0])
        self.assertEqual(buildbox.compile(self.source("Thread.Sleep(60000);"), self.place / "q"), "")
        process = buildbox.start([self.place / "q/Bank.dll", self.place], [self.place / "q"], self.place / "w")
        self.assertEqual(buildbox.finish(process, 1)[0], "time limit")

    def test_a_case_in_a_wrong_form_is_reported(self):
        self.assertEqual(buildbox.compile(self.source(ECHO % ""), self.place / "p"), "")
        self.assertIn("wrong form", buildbox.differences(self.place / "p", [{"id": "X", "start": {}}], self.place)["X"][0])


if __name__ == "__main__":
    unittest.main()
