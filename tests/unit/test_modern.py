"""Local runner for modern implementations: contract parsing, exit codes, golden comparison catches differences."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from mflib import golden, modern  # noqa: E402

FAKE = '''import sys
job = sys.argv[1]
if job == "BKPOST":
    print("ABEND POST:SD37", file=sys.stderr)
    sys.exit(0)
if job == "BKBKUP":
    print("NOT EXECUTED BACKUP", file=sys.stderr)
    sys.exit(16)
print("REPORT OF " + job)
sys.exit(8 if job == "BKREC" else 0)
'''


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "fake.py").write_text(FAKE)
        reg = {"fake": {"run": [sys.executable, str(self.tmp / "fake.py")]}}
        patcher = mock.patch.object(modern, "registry", lambda: reg)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.runner = modern.Runner("fake", self.tmp / "data", self.tmp / "out")

    def test_contract_outcomes(self):
        post, bkup, rec = (self.runner.job(j, "20270101") for j in ("BKPOST", "BKBKUP", "BKREC"))
        self.assertEqual((post.abends, post.report, post.exit_code()), (["POST:SD37"], None, 2))
        self.assertEqual((bkup.not_executed, bkup.max_rc, bkup.exit_code()), (["BACKUP"], 16, 2))
        self.assertEqual((rec.max_rc, rec.exit_code()), (8, 1))
        self.assertEqual(Path(rec.report).read_text(), "REPORT OF BKREC\n")

    def test_chain_stops_at_first_unverified_job(self):
        code, done = self.runner.day("20270102", None)
        self.assertEqual((code, [o.job for o in done]), (2, ["BKVAL", "BKBKUP"]))

    def test_golden_comparison_catches_a_wrong_report_and_rc(self):
        gold = self.tmp / "golden"
        (gold / "c").mkdir(parents=True)
        (gold / "c" / "01-BKREC.txt").write_text("REPORT OF BKREC\n")
        (gold / "c" / "manifest.json").write_text(json.dumps({"jobs": [
            {"job": "BKREC", "max_rc": 0, "abends": [], "file": "01-BKREC.txt"}]}))
        o = self.runner.job("BKREC", "20270101")
        diffs = golden.compare("c", [o.entry()], gold)
        self.assertEqual(diffs, ["job 1 BKREC: max_rc 8, golden 0"])
        Path(o.report).write_text("SOMETHING ELSE\n")
        self.assertEqual(len(golden.compare("c", [o.entry()], gold)), 2)


if __name__ == "__main__":
    unittest.main()
