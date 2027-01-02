"""Plan 34: decision packets, their score, and the gate."""
import contextlib
import copy
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import decisions as cli
from mflib import decisions, decisionscript

SCENARIO, KEY = decisions.load(decisions.HOME / "rehearsal")


class Decisions(unittest.TestCase):
    def setUp(self):
        self.packets = decisionscript.targeted(SCENARIO, KEY)

    def score(self, packets=None):
        return decisions.score(self.packets if packets is None else packets, SCENARIO, KEY)

    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_nothing_given_is_nothing_right(self):
        s = self.score([])
        self.assertEqual((s["status"], s["precision"], s["recall"]), ("not accepted", "none", "0 of 6"))

    def test_rubbish_does_not_stop_the_scorer(self):
        s = self.score([None, "x", {}, {"issues": None}, {"issues": "I01"}, {"issues": [["I01"]], "status": "escalated"}, {"issues": ["I99"]}])
        self.assertEqual(set(s["results"].values()), {"missing"})

    def test_the_same_decision_may_share_a_packet(self):
        one, two = next((n, k["with"][0]) for n, k in KEY.items() if k["with"])
        kept = [p for p in self.packets if two not in p["issues"]]
        next(p for p in kept if one in p["issues"])["issues"].append(two)
        s = self.score(kept)
        self.assertEqual((s["status"], s["packets sent to people"]), ("accepted", 5))

    def test_a_scenario_built_otherwise_is_noticed(self):
        for change in (lambda s, k: k.pop("I01"), lambda s, k: k["I01"].update({"class": "intent"}), lambda s, k: k["I05"].update(role="agent"),
                       lambda s, k: k["I01"].update(needs=["E99"]), lambda s, k: k["I03"].update({"with": ["I01"]})):
            s, k = copy.deepcopy((SCENARIO, KEY))
            change(s, k)
            self.assertTrue(decisions.profile_problems(s, k))

    def test_a_decision_falls_when_the_rights_change(self):
        scenario = copy.deepcopy(SCENARIO)
        gate = decisions.Gate(scenario, self.packets)
        gate.decide("I05", "compliance officer", "b")
        self.assertEqual(gate.objection("I05"), "")
        scenario["rights"]["release of funds"]["unsettled"] = "head of operations"
        self.assertIn("changed after", gate.act("I05"))
        self.assertEqual(gate.done, [])


if __name__ == "__main__":
    unittest.main()
