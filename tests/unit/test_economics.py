"""Plan 39: unknown is not zero, nothing is counted twice, no failed run is lost."""
import contextlib
import io
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import economics as cli
from mflib import economics


class Economics(unittest.TestCase):
    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_recorded_runs_add_up_to_the_published_sums(self):
        """evaluation/RESULTS.md: 5.05 USD for five runs of plan 23; 3.50 USD for plan 30 with its grading."""
        _, events = economics.load(economics.HOME / "measured")
        for plan, want in (("plan23", "5.04"), ("plan30", "3.50")):  # the published 5.05 was added before rounding
            self.assertEqual(sum(Fraction(e["amount"]) for e in events if e["runs"].startswith(plan) and e["unit"] == "usd" and e["amount"]), Fraction(want))

    def test_recorded_rows_are_in_the_published_tables(self):
        published = (economics.HOME.parents[1] / "RESULTS.md").read_text()
        for e in economics.load(economics.HOME / "measured")[1]:
            if e["unit"] == "usd" and e["amount"]:
                self.assertIn(e["amount"], published, e["id"])

    def test_no_report_shows_a_sum_without_its_gaps(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cli.report("measured")
        rows = [line for line in out.getvalue().splitlines() if line.startswith(("| single", "| director"))]
        self.assertTrue(len(rows) == 3 and all("known part" in r and "unavailable" in r for r in rows))


if __name__ == "__main__":
    unittest.main()
