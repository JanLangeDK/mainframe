"""Job-card credentials are added at submit time from Keychain and never stored in JCL."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import jobs  # noqa: E402

CARD = "//LABJOB  JOB (LAB),'X',CLASS=A,MSGCLASS=A,\n//             USER=HERC02\n//S1 EXEC PGM=IEFBR14\n"


class Credentials(unittest.TestCase):
    def test_adds_password_after_user(self):
        deck = jobs.with_credentials(CARD, lambda user: "PW" + user[-2:])
        self.assertIn("//             USER=HERC02,PASSWORD=PW02\n", deck)

    def test_password_upper_cased(self):
        self.assertIn("PASSWORD=AB1C,", jobs.with_credentials(CARD.replace("HERC02", "HERC02,"), lambda user: "ab1c")
                      .replace("\n", ","))

    def test_without_user_unchanged(self):
        jcl = "//LABJOB  JOB (LAB),'X',CLASS=A,MSGCLASS=A\n//S1 EXEC PGM=IEFBR14\n"
        self.assertEqual(jobs.with_credentials(jcl, lambda user: self.fail("no lookup")), jcl)

    def test_password_in_jcl_rejected(self):
        with self.assertRaises(ValueError):
            jobs.with_credentials(CARD.replace("HERC02", "HERC02,PASSWORD=X"), lambda user: "PW")

    def test_missing_keychain_item(self):
        with self.assertRaisesRegex(ValueError, "no Keychain password for HERC02"):
            jobs.with_credentials(CARD, lambda user: None)

    def test_card_too_long_does_not_echo_password(self):
        long = CARD.replace("//             USER", "//" + " " * 50 + "USER")
        with self.assertRaises(ValueError) as e:
            jobs.with_credentials(long, lambda user: "SECRET99")
        self.assertNotIn("SECRET99", str(e.exception))


if __name__ == "__main__":
    unittest.main()
