"""Offline tests of the cold backup: a restore must give a complete, separate installation directory."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import backup
from mflib import config, jobs


class BackupTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.home = self.root / "original"
        for name in backup.CONTENT:
            (self.home / name).mkdir(parents=True)
            (self.home / name / "file").write_text(name)
        self.enterContext(mock.patch.object(backup, "BACKUPS", self.root / "backups"))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        with mock.patch.object(config, "MVS_HOME", self.home):
            self.assertEqual(backup.create(), jobs.OK)
        self.archive = next((self.root / "backups").glob("*.tar.gz"))

    def restore_to(self, target: Path) -> int:
        with mock.patch.object(config, "MVS_HOME", target):
            return backup.restore(self.archive)

    def test_restore_to_a_new_directory_is_complete_and_leaves_the_original(self):
        copy = self.root / "new" / "copy"
        self.assertEqual(self.restore_to(copy), jobs.OK)
        for name in backup.CONTENT:
            self.assertEqual((copy / name / "file").read_text(), name)
            self.assertTrue((self.home / name / "file").exists())
        for name in backup.RUNTIME:
            self.assertTrue((copy / name).is_dir(), name)

    def test_restore_keeps_the_replaced_files(self):
        (self.home / "dasd/file").write_text("newer")
        self.assertEqual(self.restore_to(self.home), jobs.OK)
        self.assertEqual((self.home / "dasd/file").read_text(), "dasd")
        self.assertEqual(next(self.home.glob("pre-restore-*/dasd/file")).read_text(), "newer")

    def test_a_damaged_archive_is_refused(self):
        with open(self.archive, "ab") as fh:
            fh.write(b"x")
        copy = self.root / "copy"
        self.assertEqual(self.restore_to(copy), jobs.FAILED)
        self.assertFalse(copy.exists())
