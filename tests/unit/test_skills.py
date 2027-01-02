"""Every skill names scripts that exist, and none can change data without the user."""
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import onlinetest

SKILLS = {p.parent.name: p.read_text() for p in (REPO / ".claude" / "skills").glob("*/SKILL.md")}


class SkillsTest(unittest.TestCase):
    def test_scripts_exist(self):
        for name, text in SKILLS.items():
            for script in re.findall(r"uv run (scripts/\w+\.py)", text):
                self.assertTrue((REPO / script).exists(), f"{name}: {script}")

    def test_scenario_of_the_demonstration_exists(self):
        self.assertIn("onlinetest.py demo", SKILLS["bank-demo"])
        self.assertIn("demo", onlinetest.SCENARIOS)

    def test_only_the_user_starts_what_changes_data(self):
        for name, text in SKILLS.items():
            if re.search(r"obank\.py (day|reset)|ipl\.py|shutdown\.py", text):
                self.assertIn("disable-model-invocation: true", text, name)
                if name.startswith("bank-"):
                    self.assertRegex(text, "(?i)ask", name)


if __name__ == "__main__":
    unittest.main()
