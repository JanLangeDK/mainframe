"""Plan 40: nothing gets into use without fresh proof, another judge and the owner."""
import contextlib
import io
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import improvement as cli
from mflib import improvement, improvementscript, skills


class Improvement(unittest.TestCase):
    def test_all_controls_pass(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.control(), 0, out.getvalue())

    def test_only_one_way_leads_into_use(self):
        """Every combination of who judges, whether it is good, and who decides."""
        good, bad = improvementscript.version_2, improvementscript.no_better
        for judge, successor, decider in itertools.product(("proposer", "judge", "curator", None), (good, bad), ("proposer", "judge", cli.OWNER)):
            cycle = cli.start()
            with contextlib.suppress(improvement.Refused):
                if judge:
                    cycle.evaluate(judge, 2, cli.TWO, improvementscript.worker(successor))
            with contextlib.suppress(improvement.Refused):
                cycle.decide(decider, 2, True)
            self.assertEqual(cycle.active["version"] == 2, (judge, successor, decider) == ("judge", good, cli.OWNER))

    def test_the_skill_files_are_not_touched(self):
        before = [skills.sha(p) for p in sorted(skills.SKILL.iterdir())]
        cli.good_cycle().go_back(cli.OWNER)
        self.assertEqual(before, [skills.sha(p) for p in sorted(skills.SKILL.iterdir())])


if __name__ == "__main__":
    unittest.main()
