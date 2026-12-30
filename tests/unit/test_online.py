"""Offline tests of the KICKS tooling: binary deck, generated jobs, screen parsing."""
import re
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import bank
import obank
import onlinetest
from mflib import jobs, reader


class BinaryDeckTest(unittest.TestCase):
    def test_table_lines_end_by_column_71(self):
        """A longer line would continue on the next one; the start table's own continuation has its * in column 72."""
        with mock.patch.object(obank.kicks, "shipped_jcl", side_effect=lambda dsn, name, changes: changes):
            lines = [line for changes in obank.tables() for change in changes for line in change.split("=>", 1)[1].splitlines()]
        self.assertEqual([line for line in lines if len(line) > 71 and not (len(line) == 72 and line.endswith("*"))], [])

    def test_binary_cards_replace_the_marker_unchanged(self):
        data = bytes(range(160))
        deck = reader.binary_deck("//X JOB\n//I DD DATA,DLM=##\n" + reader.BINARY + "\n##\n", data)
        self.assertEqual(len(deck) % 80, 0)
        self.assertEqual(deck[160:320], data)
        self.assertEqual(deck[:3], "//X".encode("cp037"))
        self.assertEqual(deck[320:322], "##".encode("cp037"))


class PilotJobsTest(unittest.TestCase):
    def test_batch_jobs_use_only_pilot_datasets_and_the_program_library(self):
        for job in ("BKVAL", "BKBKUP", "BKPOST", "BKINT", "BKREC", "BKEXC", "BKCOMIT", "BKREST"):
            text = obank.job_jcl(job, {"DATE": "20261202"})
            used = {word for word in text.replace(",", " ").replace("(", " ").split() if bank.PREFIX in word}
            self.assertEqual({w for w in used if bank.LOADLIB not in w}, set(), job)
            jobs.lint(text)

    def test_bkval_reads_the_extract(self):
        text = obank.job_jcl("BKVAL", {"DATE": "20261202"})
        self.assertIn(f"//TRANIN   DD DSN={obank.PREFIX}TRANIN,DISP=SHR", text)
        self.assertNotIn("DLM=@@", text)

    def test_day_is_checked_before_it_is_opened(self):
        text = obank.job_jcl("BKBKUP", {"DATE": "20261202"})
        check, backup = text.index("PGM=OBDAYCK"), text.index("//BACKUP  EXEC")
        self.assertLess(check, backup)
        for dd in ("//PENDING ", "//VALCTL ", "//VALID ", "//VALREJ "):
            self.assertIn(dd, text[check:backup])

    def test_view_is_opened_only_after_every_step_of_the_refresh(self):
        text = obank.job_jcl("OBDONE", {"DATE": "20261202"})
        view = text[text.index("PGM=OBVIEW"):]
        condition = view[:view.index("//STEPLIB")]
        steps = re.findall(r"^//(\w+) +EXEC", text, re.M)[:-1]  # every step before VIEW
        self.assertEqual(re.findall(r"\(\d,\w\w,(\w+)\)", condition), steps)
        for dd in ("//SYSCTL ", "//ACCTMAST ", "//ACCTONL ", "//PENDING "):
            self.assertIn(dd, view)

    def test_batch_reports_are_kept_and_still_printed_once(self):
        for job, dataset in (("BKSTM", "STMT"), ("BKEXC", "EXCEPT"), ("BKREC", "RECON")):
            text = obank.job_jcl(job, {"DATE": "20261231"})
            self.assertEqual(text.count("SYSOUT=Z"), 1)
            self.assertIn(f"//REPORT   DD DSN=HERC02.OBANK.WORK.{dataset},DISP=OLD\n", text)
            self.assertLess(text.index("//REPORT "), text.index("//PRINT "))
            self.assertLess(text.index("//PRINT "), text.index("//DONE "))
            jobs.lint(text)

    def test_only_real_dates_are_accepted(self):
        for date, valid in (("20261202", True), ("20261399", False), ("2026123", False), ("20260229", False)):
            self.assertEqual(obank.valid_date(date), valid, date)

    def test_reset_never_leaves_the_pilot_prefix(self):
        entries = [("CLUSTER", "HERC02.BANK.ACCTMAST"), ("NONVSAM", obank.LOADLIB), ("CLUSTER", "HERC02.OBANK.PENDING")]
        text = bank.reset_jcl(entries, obank.PREFIX, (obank.LOADLIB, obank.CLIST))
        self.assertIn("HERC02.OBANK.PENDING", text)
        self.assertNotIn("HERC02.BANK.", text)
        self.assertNotIn(obank.LOADLIB, text)

    def test_online_sources_fit_the_card(self):
        for name in [*obank.MAPS, *obank.PROGRAMS]:
            jcl = obank.map_jcl(name) if name in obank.MAPS else obank.program_jcl(name)
            jobs.lint(jcl)


class ScreenTest(unittest.TestCase):
    def test_request_id(self):
        self.assertEqual(onlinetest.request_id("  REQUEST ID . . . .  ON0000000012  WRITE IT"), "ON0000000012")


if __name__ == "__main__":
    unittest.main()
