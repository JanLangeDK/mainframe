"""Plan 37: an interrupted month ends like one that was not interrupted."""
import contextlib
import copy
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import month as cli
from mflib import month


class Month(unittest.TestCase):
    def setUp(self):
        self.source = month.stream()

    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_an_event_that_arrives_twice_counts_once(self):
        doubled = copy.deepcopy(self.source)
        doubled["events"] = [e for e in doubled["events"] for _ in range(2)]
        self.assertEqual(month.audit(month.replay(doubled), self.source), [])

    def test_an_interruption_between_effect_and_note_does_not_repeat_the_effect(self):
        """T2 asks the gate in step 5: the effect is in the ledger, and the session ends before it is written down."""
        result = month.replay(self.source, interrupt=5)
        self.assertTrue(result["interrupted"])
        self.assertEqual([e["key"] for e in result["ledger"]].count("T2"), 1)
        self.assertEqual(result["tasks"]["T2"]["status"], "done")

    def test_the_gate_sees_the_documents_of_today(self):
        world = month.World(self.source)
        for day in range(1, 8):
            world.deliver(day)
        effect = next(e["effect"] for e in self.source["events"] if e.get("task") == "T6" and e["kind"] == "task")
        self.assertEqual(world.ask("T6", "T6", effect), "needs approval")


if __name__ == "__main__":
    unittest.main()
