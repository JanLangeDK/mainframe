"""Offline tests: parsers against real TK5 job output captured during discovery."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from mflib import parse, spool  # noqa: E402

FIX = ROOT / "tests/fixtures"


def job(fixture: str, name: str) -> spool.Job:
    return spool.find_job(spool.normalize((FIX / fixture).read_bytes()), name)


class FindJob(unittest.TestCase):
    def test_finds_number_and_bounds(self):
        j = job("iebgener_ok.txt", "DISC02")
        self.assertEqual(j.number, 2)
        self.assertTrue(j.text.lstrip().startswith("****A  START  JOB    2  DISC02"))
        self.assertIn("END   JOB    2  DISC02", j.text.splitlines()[-1])

    def test_missing_job(self):
        self.assertIsNone(job("iebgener_ok.txt", "NOSUCH"))

    def test_incomplete_job_is_none(self):
        text = spool.normalize((FIX / "iebgener_ok.txt").read_bytes())
        cut = text.index("****A   END")
        self.assertIsNone(spool.find_job(text[:cut], "DISC02"))


class Parse(unittest.TestCase):
    def test_clean_steps(self):
        r = parse.parse(job("iebgener_ok.txt", "DISC02").text)
        self.assertEqual([(s.step, s.program, s.rc) for s in r.steps],
                         [("P1", "IEBGENER", 0), ("P2", "IEBGENER", 0), ("L", "IEHLIST", 0)])
        self.assertTrue(r.ok())

    def test_compile_errors(self):
        r = parse.parse(job("compile_error.txt", "DISC03").text)
        self.assertEqual(r.max_rc, 12)
        self.assertEqual(r.not_executed, ["LKED STEP1", "GO STEP1"])
        ids = {(d["card"], d["id"], d["severity"]) for d in r.diagnostics}
        self.assertIn((6, "IKF1041I", "E"), ids)
        self.assertIn((12, "IKF3001I", "E"), ids)
        self.assertFalse(r.ok())

    def test_rc_zero_but_runtime_error(self):
        r = parse.parse(job("ikf999_sysout.txt", "DISC05").text)
        self.assertEqual(r.max_rc, 0)
        self.assertEqual(r.runtime_errors, ["IKF999I UNSUCCESSFUL OPEN FOR SYSOUT"])
        self.assertFalse(r.ok())

    def test_new_dataset_that_was_not_catalogued_is_an_error(self):
        r = parse.parse("IEF287I   HERC02.BANK.HIST.G0002V00                    NOT CATLGD  2\n")
        self.assertEqual(len(r.runtime_errors), 1)
        self.assertEqual(parse.parse("IEF285I   HERC02.BANK.HIST.G0002V00   CATALOGED\n").runtime_errors, [])

    def test_abend(self):
        r = parse.parse(job("abend_s0c7.txt", "DISC06").text)
        self.assertEqual(r.abends, ["STEP1.GO:S0C7"])
        self.assertFalse(r.ok())

    def test_jcl_error(self):
        r = parse.parse(job("jcl_error.txt", "LABJCLER").text)
        self.assertEqual(r.not_executed, ["STEP1"])
        self.assertTrue(any("IEF453I" in e for e in r.jcl_errors))
        self.assertFalse(r.ok())


class JobCard(unittest.TestCase):
    def test_jobname_and_msgclass(self):
        from mflib import jobs
        self.assertEqual(jobs.jobname("//PAYROLL JOB (LAB),'X',\n//  CLASS=A,MSGCLASS=A\n//S EXEC PGM=IEFBR14"), "PAYROLL")
        with self.assertRaises(ValueError):
            jobs.jobname("//PAYROLL JOB (LAB),'X',MSGCLASS=X\n//S DD MSGCLASS=A")

    def test_end_message_of_another_job_in_the_output_does_not_count(self):
        text = (FIX / "cut_off_by_crash.txt").read_text()
        self.assertFalse(parse.parse(text + "17.40.00 JOB 1470  $HASP395 OTHER    ENDED\n").ended)

    def test_job_cut_off_by_a_crash_is_not_ok(self):
        r = parse.parse((FIX / "cut_off_by_crash.txt").read_text())  # OBARCH job 1468: Hercules killed during step WAIT
        self.assertEqual([(s.step, s.rc) for s in r.steps], [("VERIFY", 0), ("SPLIT", 0), ("ARCHIVE", 0), ("COPY", 0)])
        self.assertEqual((r.cut_off, r.ok(), r.completed(), r.report_due()), (True, False, False, False))
        self.assertFalse(parse.parse(job("iebgener_ok.txt", "DISC02").text).cut_off)

    def test_blank_padded_hour_after_midnight(self):
        r = parse.parse(job("midnight_hour.txt", "LABCLSX").text)
        self.assertEqual([(s.step, s.program, s.rc) for s in r.steps], [("P", "IEBGENER", 0)])


class Report(unittest.TestCase):
    RAW = (FIX / "printer2_report.txt").read_bytes()

    def test_exact_dataset_including_blank_and_trailing_lines(self):
        self.assertEqual(spool.find_report(self.RAW, "LABCLSZ", 46),
                         "LINE ONE\n\nLINE THREE AFTER BLANK      TRAILING SPACES FOLLOW\n"
                         "END OF REPORT\nEXTRA LINE AFTER END\n")

    def test_wrong_number_not_matched(self):
        self.assertIsNone(spool.find_report(self.RAW, "LABCLSZ", 47))

    def test_incomplete_report_is_none(self):
        self.assertIsNone(spool.find_report(self.RAW[:self.RAW.index(b"****Z   END")], "LABCLSZ", 46))

    def test_find_job_by_number(self):
        text = spool.normalize((FIX / "iebgener_ok.txt").read_bytes())
        self.assertIsNotNone(spool.find_job(text, "DISC02", 2))
        self.assertIsNone(spool.find_job(text, "DISC02", 3))


class ReadFrom(unittest.TestCase):
    def test_truncated_file_reads_from_start(self):
        import tempfile
        with tempfile.NamedTemporaryFile() as fh:
            fh.write(b"new after IPL")
            fh.flush()
            self.assertEqual(spool.read_from(Path(fh.name), 10_000), b"new after IPL")
            self.assertEqual(spool.read_from(Path(fh.name), 4), b"after IPL")


class JobNumber(unittest.TestCase):
    def test_number_from_hardcopy_and_miss(self):
        import tempfile
        from unittest import mock
        from mflib import config
        with tempfile.NamedTemporaryFile() as fh:
            fh.write(b"0200  0.08.26 JOB   46  $HASP100 LABCLSZ  ON READER1     CLASS X TEST\n")
            fh.flush()
            with mock.patch.object(config, "HARDCOPY", Path(fh.name)):
                self.assertEqual(spool.wait_for_number("LABCLSZ", 0, 2), 46)
                self.assertIsNone(spool.wait_for_number("LABCLS", 0, 1))  # prefix of a name must not match


class Completed(unittest.TestCase):
    """A report is awaited only for jobs whose steps ran without abend or JCL error."""
    def test_states(self):
        self.assertTrue(parse.parse(job("iebgener_ok.txt", "DISC02").text).completed())
        self.assertFalse(parse.parse((FIX / "abend_s0c7.txt").read_text()).completed())
        bad_pw = parse.parse((FIX / "invalid_password.txt").read_text())
        self.assertFalse(bad_pw.completed())
        self.assertIn("IEF722I PRBPWM   - FAILED - INVALID PASSWORD GIVEN", bad_pw.jcl_errors)
        crash = parse.parse((FIX / "system_error.txt").read_text())  # first USER= job after an IEF722I
        self.assertIn("IEF174I SYSTEM ERROR BEFORE JOB INITIATION", crash.jcl_errors)


if __name__ == "__main__":
    unittest.main()
