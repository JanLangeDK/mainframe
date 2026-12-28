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


if __name__ == "__main__":
    unittest.main()
