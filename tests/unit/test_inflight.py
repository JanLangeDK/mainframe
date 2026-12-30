"""Plan 03: a job with unknown outcome blocks every further submission until MVS output or the operator settles it."""
import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import inflight as cli  # noqa: E402
import shutdown  # noqa: E402
from mflib import config, inflight, jobs, reader, spool, terminal  # noqa: E402

JCL = "//LABJOB  JOB (LAB),'X',CLASS=A,MSGCLASS=A\n//S1 EXEC PGM=IEFBR14\n"
LOG = "0000 094613 NIP IEA101A SPECIFY SYSTEM PARAMETERS\n"
READ = "0004 11.00.01 JOB    7  $HASP100 LABJOB   ON READER1     X\n"
OUTPUT = ("****A  START  JOB    7  LABJOB    X  11.00.01 AM ****\n"
          "IEFACTRT - STEP S1       PROGRAM IEFBR14  RC=0000\n"
          "****A   END   JOB    7  LABJOB    X  11.00.02 AM ****\n")


class InFlight(unittest.TestCase):
    def setUp(self):
        d = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.log, self.printer = d / "hardcopy.log", d / "prt00e.txt"
        self.log.write_text(LOG)
        self.printer.write_text("")
        (d / "prt00f.txt").write_text("")
        paths = {"HARDCOPY": self.log, "PRINTER1": self.printer, "PRINTER2": d / "prt00f.txt", "RESULTS": d / "results",
                 "JOBS_DIR": d / "results/jobs", "LOCK_FILE": d / "mainframe.lock"}
        self.enterContext(mock.patch.multiple(config, **paths))
        self.enterContext(mock.patch.multiple(inflight, FILE=d / "inflight.json", STREAMS={
            "hardcopy": self.log, "printer1": self.printer, "printer2": d / "prt00f.txt"}))
        self.enterContext(mock.patch.object(jobs, "READ_TIMEOUT", 0.05))
        self.enterContext(mock.patch.object(spool.time, "sleep"))  # poll without waiting
        self.send = self.enterContext(mock.patch.object(reader, "submit"))

    def submit(self, timeout=0.05):
        return jobs.submit_and_wait(JCL, timeout)

    def command(self, *args) -> int:
        with mock.patch("sys.argv", ["inflight.py", *args]), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            return cli.main()

    def write(self, path: Path, text: str) -> None:
        path.write_text(path.read_text() + text)

    def assert_blocked(self):
        self.send.reset_mock()
        with self.assertRaises(jobs.Unresolved):
            self.submit()
        self.send.assert_not_called()

    def test_not_seen_by_jes2_then_found_and_resolved(self):
        with self.assertRaises(jobs.JobTimeout):
            self.submit()
        self.assert_blocked()
        self.assertEqual(self.command("resolve"), jobs.TIMEOUT)
        self.write(self.log, READ)  # JES2 reads the deck late
        self.assertEqual(self.command(), jobs.TIMEOUT)
        self.assertEqual(inflight.load()["number"], 7)
        self.assert_blocked()
        self.write(self.printer, OUTPUT)
        self.command("resolve")
        self.assertIsNone(inflight.load())
        self.assertEqual(len(list(config.JOBS_DIR.glob("LABJOB-JOB00007-*.txt"))), 1)

    def test_queued_job_times_out(self):
        self.send.side_effect = lambda deck: self.write(self.log, READ)
        with self.assertRaisesRegex(jobs.JobTimeout, "JES2 job 7"):
            self.submit()
        self.assertEqual((inflight.load()["number"], inflight.load()["state"]), (7, "QUEUED"))
        self.assert_blocked()

    def test_finished_output_alone_does_not_unblock(self):
        """Otherwise repeating the command would run a mutating job a second time."""
        self.test_queued_job_times_out()
        self.write(self.printer, OUTPUT)
        self.assert_blocked()
        self.assertEqual(self.command("discard", "--confirm"), jobs.USAGE)

    def test_discard_needs_confirmation(self):
        with self.assertRaises(jobs.JobTimeout):
            self.submit()
        self.assertEqual(self.command("discard"), jobs.USAGE)
        self.assert_blocked()
        self.assertEqual(self.command("discard", "--confirm"), jobs.OK)
        self.assertIsNone(inflight.load())

    def test_nothing_sent_leaves_no_record(self):
        self.send.side_effect = ConnectionRefusedError
        with self.assertRaises(ConnectionRefusedError):
            self.submit()
        self.assertIsNone(inflight.load())

    def test_connection_lost_while_sending_is_uncertain(self):
        self.send.side_effect = ConnectionResetError
        with self.assertRaises(ConnectionResetError):
            self.submit()
        self.assert_blocked()

    def test_output_after_an_ipl(self):
        """The logs start again at an IPL and may already be longer than the old offsets."""
        self.write(self.printer, "OLD\n")
        with self.assertRaises(jobs.JobTimeout):
            self.submit()
        self.log.write_text(LOG.replace("094613", "101500"))
        self.printer.write_text(OUTPUT)
        self.command("resolve")
        self.assertIsNone(inflight.load())

    def test_restart_with_open_record(self):
        """Output printed before an IPL is lost: say so, and do not shut down with an open record."""
        with self.assertRaises(jobs.JobTimeout):
            self.submit()
        with mock.patch("sys.argv", ["shutdown.py", "--confirm"]), mock.patch.object(shutdown.console, "send") as send, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(shutdown.main(), jobs.USAGE)
        send.assert_not_called()
        self.log.write_text(LOG.replace("094613", "101500"))
        out = io.StringIO()
        with mock.patch("sys.argv", ["inflight.py"]), contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(), jobs.TIMEOUT)
        self.assertIn("MVS WAS RESTARTED SINCE", out.getvalue())

    def test_report_printed_later_is_not_lost(self):
        fixtures = Path(__file__).resolve().parents[1] / "fixtures"
        output = (fixtures / "iebgener_ok.txt").read_text()
        job, number = re.search(r"START\s+JOB\s+(\d+)\s+(\S+)", output).group(2, 1)
        inflight.identified(inflight.begin(job, True), int(number))
        self.write(self.printer, output)
        self.assertEqual(self.command("resolve"), jobs.TIMEOUT)
        self.assertIsNotNone(inflight.load())
        page = f"****Z  START  JOB {int(number):>4}  {job}  X ****\nLINE 1\n\f\n****Z   END   JOB {int(number):>4}  {job}  X ****\n"
        config.PRINTER2.write_text(page)
        self.command("resolve")
        self.assertIsNone(inflight.load())
        self.assertEqual([p.read_text() for p in config.JOBS_DIR.glob("*.report.txt")], ["LINE 1\n"])

    def test_record_has_no_deck_and_no_password(self):
        with mock.patch.object(jobs, "with_credentials", return_value="//X PASSWORD=FAKE9PW"), self.assertRaises(jobs.JobTimeout):
            self.submit()
        self.assertNotIn("FAKE9PW", inflight.FILE.read_text())


class BoundedTerminal(unittest.TestCase):
    def terminal(self, *command: str) -> terminal.S3270:
        real = terminal.subprocess.Popen
        with mock.patch.object(terminal.subprocess, "Popen", side_effect=lambda args, **options: real(command, **options)):
            return terminal.S3270()

    def test_silent_s3270_is_given_up(self):
        t = self.terminal("sleep", "30")
        with mock.patch.object(terminal, "ACTION_TIMEOUT", 0.2), self.assertRaisesRegex(terminal.TerminalError, "timeout.*Enter"):
            t.do("Enter()")
        t.close()
        self.assertIsNotNone(t.proc.returncode)

    def test_answer_and_exit(self):
        t = self.terminal("sh", "-c", "read x; echo 'data: hello'; echo ok; read x")
        self.assertEqual(t.do("Ascii()"), ["hello"])
        for _ in range(2):
            with self.assertRaises((terminal.TerminalError, BrokenPipeError)):
                t.do("Enter()")


if __name__ == "__main__":
    unittest.main()
