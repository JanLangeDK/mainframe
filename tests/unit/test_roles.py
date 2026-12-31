"""Folders per role (scripts/mflib/roles.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from mflib import roles  # noqa: E402

DISCOVERY = json.loads((roles.HOME / "restart/discovery.json").read_text())
SOURCE = {name: name.encode() for name in roles.cited(DISCOVERY)} | {"banking/cobol/SECRET.cbl": b"not cited"}


class RolesTest(unittest.TestCase):
    def setUp(self):
        self.place = tempfile.TemporaryDirectory()
        self.addCleanup(self.place.cleanup)
        self.folder = Path(self.place.name) / "role"

    def test_exactly_the_files_of_the_role(self):
        roles.make("specification", self.folder, SOURCE)
        self.assertEqual(roles.problems("specification", self.folder, SOURCE), [])
        self.assertFalse((self.folder / "banking/cobol/SECRET.cbl").exists())

    def test_builder_and_author_get_no_source_and_no_answers(self):
        for role in ("expected", "implementation"):
            self.assertEqual(set(roles.contents(role, SOURCE)), {"contract.json", "CONTRACT.md", "CASES.md"})

    def test_every_difference_is_found(self):
        roles.make("implementation", self.folder, SOURCE)
        (self.folder / "expected.json").write_text("{}")
        (self.folder / "CASES.md").write_text("other")
        (self.folder / "CONTRACT.md").unlink()
        self.assertEqual(roles.problems("implementation", self.folder, SOURCE),
                         ["too much: expected.json", "missing: CONTRACT.md", "changed: CASES.md"])

    def test_a_link_is_found(self):
        roles.make("implementation", self.folder, SOURCE)
        target = self.folder / "CASES.md"
        target.unlink()
        target.symlink_to(roles.HOME / "restart/CASES.md")
        self.assertEqual(roles.problems("implementation", self.folder, SOURCE), ["link: CASES.md"])


if __name__ == "__main__":
    unittest.main()
