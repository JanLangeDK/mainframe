"""Every banking JCL template lints after substitution (col 71, one SYSOUT=Z, no PASSWORD=)."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import chain, jobs
import bank

VALUES = {"DATE": "20270131", "TRANSACTIONS": "", "HIST": "HIST(0)", "ACCOUNTS": "X", "CUSTOMERS": "X"}


class BankingJclTest(unittest.TestCase):
    def test_templates_lint(self):
        for path in sorted((chain.BANK / "jcl").glob("*.jcl")):
            with self.subTest(job=path.stem):
                jcl = chain.job_jcl(path.stem, VALUES)
                jobs.lint(jcl)
                self.assertLessEqual(jobs.report_dds(jcl), 1)
                self.assertNotIn("PASSWORD=", jcl)
                self.assertIn("\n//             USER=HERC02\n", jcl)

    def test_source_widths(self):
        """Comment cards too: JCL ends by col 71, COBOL code and comments by col 72 (lint skips //*)."""
        for pattern, width in (("jcl/*.jcl", 71), ("cobol/*.cbl", 72), ("copybooks/*.cpy", 72)):
            for path in sorted(chain.BANK.glob(pattern)):
                for n, line in enumerate(path.read_text().splitlines(), 1):
                    self.assertLessEqual(len(line), width, f"{path.name}:{n}")

    def test_empty_placeholder_line_is_removed(self):
        jcl = chain.job_jcl("BKVAL", VALUES)
        self.assertIn("DLM=@@\n@@\n", jcl)

    def test_plan(self):
        self.assertNotIn("BKSTM", chain.plan("20270130", False))
        self.assertEqual(chain.plan("20270131", False), chain.DAILY)
        self.assertEqual(chain.plan("20270130", True)[:2], ["BKREST", "BKPOST"])
        self.assertTrue(chain.month_end("20280229"))
        self.assertFalse(chain.month_end("20270130"))


class ResetTest(unittest.TestCase):
    def test_compress_names_only_the_load_library(self):
        jcl = bank.compress_jcl()
        jobs.lint(jcl)
        self.assertEqual(re.findall(r"DSN=([^,]+),DISP=(\w+)", jcl), [(bank.LOADLIB, "OLD")])

    def test_reset_never_touches_other_datasets(self):
        jcl = bank.reset_jcl([("NONVSAM", "HERC02.BANK.WORK.HIST"), ("NONVSAM", "HERC02.BANKX.DATA"),
                              ("NONVSAM", "SYS1.PARMLIB"), ("NONVSAM", bank.LOADLIB),
                              ("CLUSTER", "HERC02.BANK.ACCTMAST"), ("GDG BASE", "HERC02.BANK.HIST")])
        self.assertIn("HERC02.BANK.WORK.HIST", jcl)
        self.assertIn("DELETE HERC02.BANK.ACCTMAST CLUSTER", jcl)
        for other in ("HERC02.BANKX.DATA", "SYS1.PARMLIB", bank.LOADLIB):
            self.assertNotIn(other, jcl)


if __name__ == "__main__":
    unittest.main()
