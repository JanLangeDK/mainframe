"""Plan 02: resets need confirmation, the listener audit fails closed, passwords never reach evidence."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import bank  # noqa: E402
import obank  # noqa: E402
import status  # noqa: E402
from mflib import config, credentials, evaluate, jobs, spool  # noqa: E402


class ResetConfirmation(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(config, "IS_NORMAL", True))
        self.submit = self.enterContext(mock.patch.object(jobs, "submit_and_wait", side_effect=AssertionError("job sent")))
        self.enterContext(mock.patch("sys.stderr"))

    def test_unconfirmed_reset_sends_no_job(self):
        self.assertEqual(bank.reset(), jobs.USAGE)
        self.assertEqual(obank.reset(obank.BASE / "accounts.txt"), jobs.USAGE)
        self.submit.assert_not_called()

    def test_jobs_that_overwrite_data_need_confirmation(self):
        files = [f"--file={k}={obank.BASE / f}" for k, f in (("ACCOUNTS", "accounts.txt"), ("CUSTOMERS", "customers.txt"))]
        card = f"--file=TRANSACTIONS={bank.BANK.parent / 'tests/banking/detail/asked_1.txt'}"
        for tool, args in ((obank, ["run", "OBINIT"]), (bank, ["run", "BKLOADM", *files]), (bank, ["run", "BKFIXV", card]),
                           (obank, ["run", "BKFIXV"])):
            with self.subTest(tool=tool.__name__), mock.patch("sys.argv", ["x", *args]):
                self.assertEqual(tool.main(), jobs.USAGE)
        self.submit.assert_not_called()

    def test_an_evaluation_run_is_no_exception(self):
        with mock.patch.dict("os.environ", {"MF_EXPERIMENT": "1"}):
            self.assertFalse(bank.may_reset(bank.PREFIX, False))
            self.assertFalse(bank.may_reset(obank.PREFIX, False))

    def test_an_evaluation_with_mvs_is_refused_on_the_normal_mvs(self):
        with mock.patch.object(evaluate, "load_task", return_value=(None, {"id": "T0", "mvs": True})), mock.patch.object(evaluate, "execute", side_effect=AssertionError("started")), \
                mock.patch.object(evaluate, "variants", return_value={"noop": {"kind": "control"}}):
            with self.assertRaisesRegex(ValueError, "only on a staging copy"):
                evaluate.run("T0", "noop", "none")

    def test_confirmed_reset_goes_on(self):
        with self.assertRaisesRegex(AssertionError, "job sent"):
            bank.reset(confirm=True)

    def test_staging_copy_needs_no_confirmation(self):
        with mock.patch.object(config, "IS_NORMAL", False):
            self.assertTrue(bank.may_reset(bank.PREFIX, False))


def lsof(code: int, out: str = "", err: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(["lsof"], code, out, err)


def names(*sockets: str) -> str:
    return "p1\n" + "".join(f"f{i}\nn{name}\n" for i, name in enumerate(sockets))


READY = names(f"127.0.0.1:{config.TSO_PORT}", f"127.0.0.1:{config.READER_PORT}")


class ThisInstallation(unittest.TestCase):
    def test_only_processes_working_in_this_directory(self):
        home = config.MVS_HOME.resolve()
        found = subprocess.CompletedProcess([], 0, "1\n2\n3\n", "")
        with mock.patch.object(status.subprocess, "run", return_value=found), \
                mock.patch.object(status, "working_directory", side_effect=[home, Path("/staging/a"), None]):
            self.assertEqual(status.hercules_pids(), [1, 3])  # unknown counts as running: refuse rather than damage


    def test_process_search_failed(self):
        with mock.patch.object(status.subprocess, "run", return_value=subprocess.CompletedProcess([], 3, "", "broken")), \
                self.assertRaises(status.AuditError):
            status.hercules_pids()

    def test_no_lsof(self):
        with mock.patch.object(status.subprocess, "run", side_effect=FileNotFoundError("lsof")):
            self.assertIsNone(status.working_directory("1"))


class ListenerAudit(unittest.TestCase):
    def audit(self, *results):
        with mock.patch.object(status.subprocess, "run", side_effect=results):
            return status.listeners(1)

    def test_listeners_and_no_udp(self):
        self.assertEqual(len(self.audit(lsof(0, READY), lsof(1))), 2)

    def test_unclear_results_are_not_safe(self):
        for bad in (lsof(1, "", "lsof: permission denied"), lsof(1), lsof(0), lsof(0, "garbage\n"), lsof(2),
                    lsof(0, "p1\nf3\n"), lsof(0, names("127.0.0.1:9999")), FileNotFoundError("lsof"),
                    subprocess.TimeoutExpired("lsof", 30)):
            with self.subTest(bad=bad), self.assertRaises(status.AuditError):
                self.audit(bad, lsof(1))

    def exit_code(self, options=("--no-mvs",), **listeners) -> int:
        with mock.patch.object(status, "hercules_pids", return_value=[1]), mock.patch.object(status, "listeners", **listeners), \
                mock.patch.object(status, "port_open", return_value=True), mock.patch.object(status.console, "available"), \
                mock.patch.object(status, "report_mvs", return_value=False), \
                mock.patch("sys.argv", ["status.py", *options]), mock.patch("builtins.print"):
            return status.main()

    def test_exit_codes(self):
        self.assertEqual(self.exit_code(return_value=["127.0.0.1:3270"]), 0)
        self.assertEqual(self.exit_code(return_value=["*:3270"]), 2)
        self.assertEqual(self.exit_code(side_effect=status.AuditError("x")), 2)
        self.assertEqual(self.exit_code((), return_value=["127.0.0.1:3270"]), 1)
        self.assertEqual(self.exit_code((), return_value=["*:3270"]), 2)  # exposure counts more than a silent MVS


class Redaction(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(credentials, "_used", {"Fake9pw"}))

    def test_job_card_and_used_password(self):
        text = credentials.redact("// USER=HERC02,PASSWORD=OTHER1,CLASS=A\nIKJ FAKE9PW INVALID\nXFAKE9PW 1,500.00")
        self.assertEqual(text, "// USER=HERC02,PASSWORD=********,CLASS=A\nIKJ ******** INVALID\nXFAKE9PW 1,500.00")

    def test_password_change_on_job_card(self):
        self.assertEqual(credentials.redact("PASSWORD=(OLD1,NEW1),X"), "PASSWORD=********,X")

    def test_saved_job_has_no_password(self):
        job = spool.Job("LABJOB", 7, "//  USER=HERC02,PASSWORD=FAKE9PW\n", "REPORT FAKE9PW\n")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "JOBS_DIR", Path(d)):
            jobs.save(job)
            saved = "".join(p.read_text() for p in Path(d).iterdir())
        self.assertNotIn("FAKE9PW", saved.upper())


if __name__ == "__main__":
    unittest.main()
