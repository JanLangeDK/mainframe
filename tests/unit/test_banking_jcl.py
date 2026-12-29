"""Every banking JCL template lints after substitution (col 71, one SYSOUT=Z, no PASSWORD=)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import chain, jobs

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

    def test_empty_placeholder_line_is_removed(self):
        jcl = chain.job_jcl("BKVAL", VALUES)
        self.assertIn("DLM=@@\n@@\n", jcl)

    def test_plan(self):
        self.assertNotIn("BKSTM", chain.plan("20270130", False))
        self.assertEqual(chain.plan("20270131", False), chain.DAILY)
        self.assertEqual(chain.plan("20270130", True)[:2], ["BKREST", "BKPOST"])
        self.assertTrue(chain.month_end("20280229"))
        self.assertFalse(chain.month_end("20270130"))


if __name__ == "__main__":
    unittest.main()
