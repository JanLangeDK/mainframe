"""The access list that is installed and the one the tests of every version use must be the same."""
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

ROLES = {"T": "teller", "S": "supervisor"}


class AccessListTest(unittest.TestCase):
    def test_fixture_is_the_installed_list(self):
        cards = [line.split() for line in (REPO / "banking/online/access.txt").read_text().splitlines()]
        installed = {user: (ROLES[role], accounts or "all") for user, role, *accounts in cards}
        case = json.loads((REPO / "tests/online/access.json").read_text())
        self.assertEqual({a["user"]: (a["role"], a["accounts"]) for a in case["access"]}, installed)


if __name__ == "__main__":
    unittest.main()
