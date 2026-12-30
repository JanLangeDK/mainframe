"""The contract of the online bank is complete: every capability has rules, sources, reusable code and cases that exist."""
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import equivalence
import kicksbank

CONTRACT = (REPO / "modernization" / "online" / "CONTRACT.md").read_text()
ROWS = [[cell.strip() for cell in line.strip("|").split("|")] for line in CONTRACT.splitlines() if re.match(r"\| C\d\d ", line)]
CASES = equivalence.cases()
SEMANTIC = REPO / "modernization" / "banking" / "csharp" / "semantic"
PLAN_19 = ["Roles", "Customer search", "Account inquiry", "Deposit", "status", "Retry", "Posting", "Interest", "History", "Statements", "Exceptions", "Reconciliation", "Business day",
           "Batch status", "Restart", "Publishing", "Old requests"]


class ContractTest(unittest.TestCase):
    def test_every_capability_of_the_plan_has_a_row(self):
        self.assertEqual(len(ROWS), len(PLAN_19))
        for word, row in zip(PLAN_19, ROWS):
            self.assertIn(word, row[1])
            self.assertTrue(all(row), row)

    def test_rules_exist(self):
        texts = (REPO / "docs/banking/REQUIREMENTS.md").read_text() + (REPO / "docs/DECISIONS.md").read_text()
        for row in ROWS:
            for rule in row[2].split(", "):
                self.assertIn(rule, texts)

    def test_every_business_rule_is_covered_or_belongs_to_the_batch_input(self):
        rules = set(re.findall(r"^- \*\*(BR-\w\d\d)\*\*", (REPO / "docs/banking/REQUIREMENTS.md").read_text(), re.M))
        named = {rule for row in ROWS for rule in row[2].split(", ")}
        batch_input = {"BR-V01", "BR-V02", "BR-V03", "BR-V04", "BR-V07", "BR-V08"}  # of the daily file; tests/banking covers them
        self.assertEqual(rules - named, batch_input)

    def test_sources_exist(self):
        names = {p.stem for folder in ("banking/cobol", "banking/jcl", "banking/online/cobol", "banking/online/jcl", "banking/online/asm") for p in (REPO / folder).glob("*")}
        for row in ROWS:
            self.assertLessEqual(set(row[3].split(", ")), names, row[0])

    def test_reused_code_exists(self):
        for row in ROWS:
            for member in row[5].split(", "):
                if member != "new":
                    kind, name = member.split(".")
                    code = "".join(p.read_text() for p in SEMANTIC.glob("*.cs") if re.search(rf"class {kind}\b", p.read_text()))
                    self.assertRegex(code, rf"public [^=;\n]*\b{name}\b", member)

    def test_every_case_belongs_to_a_capability(self):
        self.assertEqual({number for row in ROWS for number in row[6].split(", ")}, {name[:2] for name in CASES})


class CasesTest(unittest.TestCase):
    def steps(self):
        return [(name, step) for name, case in CASES.items() for step in case["steps"]]

    def test_steps_are_known_and_expect_something(self):
        for name, step in self.steps():
            self.assertTrue(callable(getattr(kicksbank.KicksBank, step["do"], None)), f"{name}: {step['do']}")
            self.assertTrue(step["expect"], name)

    def test_steps_and_outcomes_are_in_the_contract(self):
        for name, step in self.steps():
            wanted = step["expect"].get("any_of", [step["expect"]])
            words = [step["do"], *(w["outcome"] for w in wanted if "outcome" in w), *(step[k] for k in ("stop", "interrupt") if k in step)]
            for word in words:
                self.assertTrue(word in CONTRACT or name.startswith("02"), f"{name}: {word}")

    def test_no_request_is_used_before_it_has_a_number(self):
        for name, case in CASES.items():
            known = {"UNKNOWN"}
            for step in case["steps"]:
                if step["do"] in ("find", "finish"):
                    self.assertIn(step["ref"], known, name)
                known.add(step.get("ref"))


class MatchTest(unittest.TestCase):
    def test_more_fields_are_allowed_but_not_more_list_elements(self):
        self.assertTrue(equivalence.matches({"a": 1, "b": 2}, {"a": 1}))
        self.assertFalse(equivalence.matches({"a": [1, 2]}, {"a": [1]}))
        self.assertFalse(equivalence.matches({"a": [2, 1]}, {"a": [1, 2]}))

    def test_absent_and_any_of(self):
        self.assertTrue(equivalence.matches({}, {"a": None}))
        self.assertFalse(equivalence.matches({"a": "1.00"}, {"a": None}))
        self.assertTrue(equivalence.matches({"a": 2}, {"any_of": [{"a": 1}, {"a": 2}]}))
        self.assertFalse(equivalence.matches({"a": 3}, {"any_of": [{"a": 1}, {"a": 2}]}))


class ScreenTest(unittest.TestCase):
    def test_money_and_fields(self):
        self.assertEqual([kicksbank.money(text) for text in ("1,500.00", "- 25.00", "75.00-", "-        100.50")], ["1500.00", "-25.00", "-75.00", "-100.50"])
        screen = "  STATUS . . . . . .  ACTIVE              LAST ACTIVE   20261202\n  BATCH DAY. . . . .\n  POSTED BALANCE . .           1,490.00   AFTER"
        self.assertEqual(kicksbank.field("  POSTED BALANCE . .           1,025.00-  AFTER THE DAY", "POSTED BALANCE"), "1,025.00-")
        self.assertEqual([kicksbank.field(screen, label) for label in ("STATUS", "BATCH DAY", "POSTED BALANCE")], ["ACTIVE", "", "1,490.00"])

    def test_a_blank_amount_is_none_and_not_the_next_caption(self):
        self.assertIsNone(kicksbank.money_field("  POSTED BALANCE . .                      AFTER THE BUSINESS DAY", "POSTED BALANCE"))
        self.assertEqual(kicksbank.money_field("  POSTED BALANCE . .           1,025.00-  AFTER THE BUSINESS DAY", "POSTED BALANCE"), "-1025.00")

    def test_the_longer_message_wins(self):
        self.assertEqual(kicksbank.outcome("TO ACCOUNT NOT FOUND."), "to_account_not_found")
        self.assertEqual(kicksbank.outcome("FROM ACCOUNT NOT FOUND."), "account_not_found")
        self.assertEqual(kicksbank.outcome("ALREADY RECORDED BEFORE. NOT RECORDED AGAIN."), "already_recorded")


if __name__ == "__main__":
    unittest.main()
