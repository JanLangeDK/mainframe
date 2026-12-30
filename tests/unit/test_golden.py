"""Golden masters: capture only verified clean runs, accept only reviewed candidates, never overwrite."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import golden


class GoldenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.cand, self.gold = self.tmp / "cand", self.tmp / "gold"
        (self.tmp / "r1.txt").write_text("BKVAL VALIDATION   \nRECORDS READ  3\n")
        (self.tmp / "r2.txt").write_text("BKPOST POSTING\n")
        self.reports = [{"job": "BKVAL", "number": 11, "max_rc": 4, "abends": [], "report": str(self.tmp / "r1.txt")},
                        {"job": "BKBKUP", "number": 12, "max_rc": 0, "abends": [], "report": None},
                        {"job": "BKPOST", "number": 13, "max_rc": 0, "abends": [], "report": str(self.tmp / "r2.txt")}]
        self.result = {"case": "posting", "ok": True, "commit": "abc", "reports": self.reports}

    def captured(self):
        return golden.capture(self.result, "run.json", self.cand)

    def review(self, text):
        path = self.tmp / "review.md"
        path.write_text(text)
        return path

    def test_capture_normalises_and_lists_files(self):
        manifest = json.loads((self.captured() / "manifest.json").read_text())
        self.assertEqual([j["file"] for j in manifest["jobs"]], ["01-BKVAL.txt", None, "03-BKPOST.txt"])
        self.assertEqual((self.cand / "posting" / "01-BKVAL.txt").read_text(), "BKVAL VALIDATION\nRECORDS READ  3\n")

    def test_capture_refuses_failed_or_dirty_runs(self):
        lost = [{"job": "BKVAL", "number": 11, "max_rc": 0, "abends": [], "report": None}]
        for change in ({"ok": False}, {"commit": "abc-dirty"}, {"reports": lost}):
            with self.assertRaises(golden.Refused):
                golden.capture(self.result | change, "run.json", self.cand)

    def test_abended_job_without_report_is_recorded(self):
        self.result["reports"].append({"job": "BKPOST", "number": 14, "max_rc": 0, "abends": ["POST:SD37"],
                                       "report": None})
        manifest = json.loads((self.captured() / "manifest.json").read_text())
        self.assertEqual(manifest["jobs"][-1]["abends"], ["POST:SD37"])

    def test_refused_job_without_report_is_recorded(self):
        self.result["reports"].append({"job": "BKPOST", "number": 14, "max_rc": 16, "abends": [], "report": None})
        manifest = json.loads((self.captured() / "manifest.json").read_text())
        self.assertEqual((manifest["jobs"][-1]["max_rc"], manifest["jobs"][-1]["file"]), (16, None))

    def test_accept_needs_review_naming_case_and_digest(self):
        manifest = self.captured() / "manifest.json"
        with self.assertRaises(golden.Refused):
            golden.accept("posting", self.review("posting looks fine"), self.cand, self.gold)
        golden.accept("posting", self.review(f"posting {golden.digest(manifest)} PASS"), self.cand, self.gold)
        self.assertTrue((self.gold / "posting" / "03-BKPOST.txt").exists())

    def test_accept_never_overwrites(self):
        manifest = self.captured() / "manifest.json"
        review = self.review(f"posting {golden.digest(manifest)}")
        golden.accept("posting", review, self.cand, self.gold)
        with self.assertRaises(golden.Refused):
            golden.accept("posting", review, self.cand, self.gold)

    def test_compare(self):
        golden.accept("posting", self.review(f"posting {golden.digest(self.captured() / 'manifest.json')}"),
                      self.cand, self.gold)
        self.assertEqual(golden.compare("posting", self.reports, self.gold), [])
        self.assertIsNone(golden.compare("other", self.reports, self.gold))
        (self.tmp / "r2.txt").write_text("BKPOST POSTING CHANGED\n")
        self.assertEqual(golden.compare("posting", self.reports, self.gold),
                         ["job 3 BKPOST: report differs from the golden master"])
        self.assertTrue(golden.compare("posting", self.reports[:1], self.gold))
        changed_rc = [self.reports[0] | {"max_rc": 16}] + self.reports[1:]
        self.assertIn("job 1 BKVAL: max_rc 16, golden 4", golden.compare("posting", changed_rc, self.gold))


if __name__ == "__main__":
    unittest.main()
