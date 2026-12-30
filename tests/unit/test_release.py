"""The offline checks must notice a changed golden master, a changed fixture and a secret."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import offline
import release
from mflib import golden, secrets

LOG = """JOB BKPOST (JES2 job 1693) -> OK  max RC=0
  step POST              BKPOST    RC=0000
JOB BKCOMIT (JES2 job 1700) -> NOT OK  max RC=16
"""


REGRESSION = "PASS    payroll/basic  job=4001  /x/jobs/RBASIC-JOB04001.txt\n"


class GoldenTest(unittest.TestCase):
    def test_a_folder_without_manifest_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(golden.GOLDEN / "daily", Path(tmp) / "daily")
            (Path(tmp) / "daily/manifest.json").unlink()
            self.assertEqual(offline.golden_masters(Path(tmp)), ["daily: no manifest"])

    def test_a_changed_missing_or_extra_report_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "golden"
            shutil.copytree(golden.GOLDEN / "daily", folder / "daily")
            self.assertEqual(offline.golden_masters(folder), [])
            report = folder / "daily" / "03-BKPOST.txt"
            report.write_text(report.read_text().replace("0", "1", 1))
            (folder / "daily" / "05-BKREC.txt").unlink()
            (folder / "daily" / "99-NEW.txt").write_text("x\n")
            self.assertEqual([p.split(":")[0] for p in offline.golden_masters(folder)], ["daily/03-BKPOST.txt", "daily/05-BKREC.txt", "daily/99-NEW.txt"])


class SecretsTest(unittest.TestCase):
    def test_every_kind_is_found_without_showing_it(self):
        value = "Ab1" * 12  # put together here, so that this file itself stays clean
        samples = {"private key": "-----BEGIN RSA PRIVATE" + " KEY-----", "token": "gh" + "p_" + value, "key assignment": 'APP_KEY = "' + value + '"',
                   "JCL password": "//X JOB (A),'B',USER=HERC02,PASS" + "WORD=" + value[:8], "mail address": "some.body" + "@" + "company.dk"}
        self.assertEqual(set(samples), set(secrets.PATTERNS))
        for kind, text in samples.items():
            self.assertEqual(secrets.find("first line\n" + text), [f"{kind} in line 2"])

    def test_short_unquoted_and_embedded_values_are_found(self):
        for text in ("pass" + "word = 'Ab!12'", "MY_API_" + "KEY=" + "Ab1" * 8, 'card = "USER=HERC02,PASS' + 'WORD=ABC123"', "//X JOB (A),'B',CLASS=A,PASS" + "WORD=ABC123",
                     "//   PASS" + "WORD=ABC123", "USER=HERC02,CLASS=A,PASS" + "WORD=ABC123"):
            self.assertEqual(len(secrets.find(text)), 1, text)

    def test_ordinary_text_is_clean(self):
        self.assertEqual(secrets.find("never `PASSWORD=`; password = credentials.password(user)\nnoreply@anthropic.com\n"), [])


class ManifestTest(unittest.TestCase):
    def manifest(self, tmp: str, code: int = 0, missing: int = 0, verdict: str = "PASS", qa_run: dict | None = None) -> tuple[int, Path]:
        folder = Path(tmp) / "run"
        folder.mkdir()
        for name in release.ALL_SUITES:
            (folder / f"{name.replace(' ', '_').replace('/', '-')}.log").write_text(REGRESSION if name.startswith("regress") else LOG)
        head = release.git("rev-parse", "HEAD").decode().strip()
        (folder / "summary.json").write_text(json.dumps({"commit": head, "environment": {"mvs": "TEST"}, "suites": {
            name: {"exit": code, "where": "copy a", "seconds": 1} for name in sorted(release.ALL_SUITES)[missing:]}}))
        (folder / "report.json").write_text(json.dumps({"commit": head, "check": "offline", "verdict": "PASS"} | (qa_run or {})))
        with mock.patch.object(release, "RELEASES", Path(tmp) / "releases"):
            return release.create("test", folder, Path("README.md"), verdict, [folder], ["one open finding"]), Path(tmp) / "releases" / "test.json"

    def test_manifest_names_jobs_and_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, path = self.manifest(tmp)
            manifest = json.loads(path.read_text())
            self.assertEqual(code, 0)
            self.assertEqual(manifest["suites"]["banktest.py daily"]["jobs"], ["BKPOST 1693 OK  max RC=0", "BKCOMIT 1700 NOT OK  max RC=16"])
            self.assertEqual(manifest["suites"]["regress.py payroll"]["jobs"], ["payroll/basic 4001 PASS"])
            self.assertEqual(manifest["suites"]["banktest.py daily"]["where"], "MVS, staging copy a")
            self.assertEqual(release.problems(manifest), [])

    def test_changes_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = json.loads(self.manifest(tmp)[1].read_text())
        first = next(iter(manifest["fixtures"]))
        for change, expected in (({"fixtures": manifest["fixtures"] | {first: "0" * 64}}, first), ({"commit": "0" * 40}, "not in the history"),
                                 ({"qa": manifest["qa"] | {"sha256": "0" * 64}}, "README.md"), ({"extra": 1}, "extra"), ({"suites": {}}, "no suites"),
                                 ({"qa": manifest["qa"] | {"verdict": "FAIL"}}, "did not pass")):
            found = release.problems(manifest | change)
            self.assertEqual(len(found), 1)
            self.assertIn(expected, found[0])

    def test_a_partial_run_gets_no_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, path = self.manifest(tmp, missing=1)
            self.assertEqual((code, path.exists()), (5, False))

    def test_an_mvs_suite_without_jobs_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "x.log").write_text("nothing ran\n")
            with self.assertRaises(ValueError):
                release.suite("x", {"exit": 0, "where": "copy a"}, Path(tmp))

    def test_a_failed_review_or_qa_run_gets_no_manifest(self):
        for change in ({"verdict": "FAIL"}, {"qa_run": {"verdict": "INVALID"}}, {"qa_run": {"commit": "0" * 40}}):
            with tempfile.TemporaryDirectory() as tmp:
                code, path = self.manifest(tmp, **change)
                self.assertEqual((code, path.exists()), (5, False), change)

    def test_a_failed_run_gets_no_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, path = self.manifest(tmp, code=2)
            self.assertEqual((code, path.exists()), (5, False))


if __name__ == "__main__":
    unittest.main()
