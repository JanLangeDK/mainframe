"""connect() must pause after the USS logon screen appears (input typed at once is lost ~20%)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import terminal  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
