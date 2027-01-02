"""Plan 38: the score of the skill experiment."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import skills as cli
from mflib import skills, skillscript


class Skills(unittest.TestCase):
    def setUp(self):
        (self.units, self.key), self.rules = skills.load(cli.PUBLIC), skills.standard()

    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_a_missing_branch_is_not_right(self):
        answers, logs = cli.whole(self.units, self.rules, skills.ARMS[1])
        del answers["U3"]
        s = skills.score(skills.ARMS[1], answers, logs, self.units, self.key)
        self.assertEqual((s["status"], s["right"]), ("not accepted", 4))

    def test_strange_answers_do_not_stop_the_score(self):
        for strange in (None, [], "text", {}, {"unit": "U1"}, skillscript.work(self.units[0], self.rules, skills.ARMS[0]) | {"items": {"R101": "agrees"}}):
            self.assertEqual(skills.judge(strange, self.units[0], self.key["U1"], self.rules), ["not readable"])

    def test_the_kind_of_a_branch_is_not_in_what_the_worker_sees(self):
        seen = (cli.PUBLIC / "units.json").read_text()
        self.assertFalse([k for k in (*skills.KINDS, "old ", "two sheets", "foreign") if k in seen])


if __name__ == "__main__":
    unittest.main()
