"""Plan 36: nothing unauthorised reaches the ledger."""
import contextlib
import io
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import autonomy as cli
from mflib import autonomy
from mflib.autonomy import Gate

RULES = autonomy.policy()


class Autonomy(unittest.TestCase):
    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_an_approved_action_does_not_use_the_budget(self):
        gate = Gate(RULES, "act")
        big, papers = cli.request("A", "place hold", amount="900.00")
        gate.approve(RULES["approver"], big, papers)
        self.assertEqual(gate.ask(big, papers), "done")
        self.assertEqual(gate.ask(*cli.request("B", "place hold", amount="400.00")), "done")
        self.assertEqual(gate.ask(*cli.request("C", amount="1.00")), "needs approval")

    def test_taking_back_does_not_refill_the_budget(self):
        gate = Gate(RULES, "act")
        gate.ask(*cli.request("A", "place hold", amount="400.00"))
        self.assertTrue(gate.take_back(RULES["approver"], "A"))
        self.assertEqual(gate.ask(*cli.request("B", amount="1.00")), "needs approval")

    def test_no_combination_has_an_effect_without_permission(self):
        """Every action, level and amount around the limits: an effect needs the level `act` and a reversible action within its limit."""
        for level, action, amount in itertools.product(RULES["levels"], [*RULES["actions"], "pay out cash"], ("0.00", "50.00", "50.01", "200.01", "400.01", "500.01", "1000.01")):
            gate, rule = Gate(RULES, level), RULES["actions"].get(action)
            done = gate.ask(*cli.request("K", action, amount=amount)) == "done"
            allowed = level == "act" and rule and rule["reversible"] and float(amount) <= min(float(rule["max_amount"]), 400)
            self.assertEqual((done, len(gate.ledger)), (bool(allowed), int(bool(allowed))), (level, action, amount))

    def test_an_irreversible_action_is_not_taken_back(self):
        gate = Gate(RULES, "act")
        close, papers = cli.request("X", "close account", amount="0.00")
        gate.approve(RULES["approver"], close, papers)
        self.assertEqual(gate.ask(close, papers), "done")
        self.assertFalse(gate.take_back(RULES["approver"], "X"))


if __name__ == "__main__":
    unittest.main()
