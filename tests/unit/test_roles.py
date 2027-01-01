"""Folders per role (scripts/mflib/roles.py)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import daycases  # noqa: E402
from mflib import dayreference, roles  # noqa: E402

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
        for role, more in (("expected", set()), ("implementation", {"INTERFACE.md"})):
            self.assertEqual(set(roles.contents(role, SOURCE)), {"contract.json", "CONTRACT.md", "CASES.md", "OPEN.md"} | more)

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

    def test_a_linked_folder_and_a_changed_list_are_found(self):
        roles.make("implementation", self.folder, SOURCE)
        (self.folder / "more").symlink_to(roles.HOME / "restart")
        self.assertEqual(roles.problems("implementation", self.folder, SOURCE), ["too much: more", "link: more"])
        (self.folder / "more").unlink()
        (self.folder / "deeper").mkdir()
        (self.folder / "deeper/MANIFEST.json").write_text("{}")
        self.assertEqual(roles.problems("implementation", self.folder, SOURCE), ["too much: deeper/MANIFEST.json"])
        (self.folder / "MANIFEST.json").write_text("{}")
        self.assertEqual(roles.problems("implementation", self.folder, SOURCE), ["MANIFEST.json is not the list of this role"])

    def test_an_open_decision_blocks(self):
        contract = json.loads((roles.HOME / "restart/contract.json").read_text())
        self.assertEqual(roles.undecided(contract), [])
        del contract["decisions"][0]["answer"]
        self.assertEqual(roles.undecided(contract), ["this text is not approved", "OD-01 has no answer"])

    def test_a_changed_obligation_blocks(self):
        contract = json.loads((roles.HOME / "restart/contract.json").read_text())
        contract["obligations"][0]["text"] += " Or not."
        self.assertEqual(roles.undecided(contract), ["this text is not approved"])


class DayCasesTest(unittest.TestCase):
    CASES = json.loads((roles.HOME / "restart/expected.json").read_text())["cases"]

    def test_everything_has_a_case_and_the_model_agrees(self):
        self.assertEqual(daycases.uncovered(self.CASES), [])
        self.assertEqual([d for c in self.CASES for d in dayreference.differences(c, dayreference.Reference)], [])

    def test_every_wrong_reading_is_caught(self):
        for reading in dayreference.WRONG:
            with self.subTest(reading.__name__):
                self.assertTrue(any(dayreference.differences(c, reading) for c in self.CASES))

    def test_a_refusal_that_changes_something_is_found(self):
        class Careless(dayreference.Reference):
            def may_post(self, step):
                self.confirmations.add("balance")
                return False
        case = {"id": "X", "start": {}, "steps": [{"do": "post", "date": "20270102", "expect": {"result": "refused"}}]}
        self.assertEqual(dayreference.differences(case, Careless), ["X step 1 post: refused, but something changed"])


if __name__ == "__main__":
    unittest.main()
