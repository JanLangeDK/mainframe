"""connect() must pause after the USS logon screen appears (input typed at once is lost ~20%)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import tso  # noqa: E402
from mflib import terminal  # noqa: E402
from mflib.terminal import TerminalError  # noqa: E402


class FakeS3270(terminal.S3270):
    def __init__(self):
        self.actions = []

    def do(self, action):
        self.actions.append(action)
        return ["Logon ===>"] if action == "Ascii()" else []


class Connect(unittest.TestCase):
    def test_settles_after_logon_screen(self):
        t = FakeS3270()
        with mock.patch.object(terminal.time, "sleep") as sleep:
            t.connect()
        self.assertEqual(t.actions[-1], "Ascii()")
        sleep.assert_called_with(terminal.USS_SETTLE)
        self.assertGreaterEqual(terminal.USS_SETTLE, 0.5)


class LostReadyLineTest(unittest.TestCase):
    """TSO was at READY but the terminal never showed it (acceptance run 20261230-153918, copy a)."""

    class Terminal:
        def __init__(self, screens):
            self.screens, self.enters = screens, 0

        def type_enter(self, text=""):
            self.enters += 1

        def wait_for(self, texts, timeout):
            screen = self.screens.pop(0)
            for text in texts:
                if text in screen:
                    return text, screen
            raise TerminalError(screen)

    def test_enter_brings_the_line_back(self):
        t = self.Terminal(["CLST020 LIST data set not allocated", "READY"])
        self.assertEqual(tso.to_ready(t, ask_again=True), "READY")
        self.assertEqual(t.enters, 1)

    def test_only_when_asked(self):
        with self.assertRaises(TerminalError):
            tso.to_ready(self.Terminal(["CLST020 LIST data set not allocated", "READY"]))

    def test_a_dead_session_is_still_an_error(self):
        with self.assertRaises(TerminalError):
            tso.to_ready(self.Terminal(["nothing", "nothing"]), ask_again=True)


if __name__ == "__main__":
    unittest.main()
