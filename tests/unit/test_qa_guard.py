"""The QA Bash guard must allow verification and block writes."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "guard", Path(__file__).resolve().parents[2] / ".claude/hooks/qa_bash_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class Guard(unittest.TestCase):
    def test_allows(self):
        for c in ["uv run scripts/regress.py payroll", "uv run scripts/compare.py --volume 100 2>&1 | tail -5",
                  "grep -n IKF results/jobs/X.txt", "git diff", "uv run python -m unittest discover -s tests/unit",
                  "cat cobol/PAYROLL.cbl | head -20", "sed -n 1,5p cobol/PAYROLL.cbl", "find results -name '*.json'"]:
            self.assertIsNone(guard.check(c), c)

    def test_blocks(self):
        for c in ["rm -rf cobol", "echo x > cobol/PAYROLL.cbl", "sed -i '' s/a/b/ cobol/PAYROLL.cbl",
                  "uv run scripts/submit.py x.jcl", "uv run scripts/probe.py", "uv run scripts/shutdown.py --confirm", "cp a b",
                  "cat x | tee cobol/y", "find . -delete", "python3 -c 'open(\"x\",\"w\")'", "ls; rm x",
                  "uv run scripts/console.py --force '/$PJES2'", "echo $(rm x)",
                  "sed -n 'w cobol/x' README.md", "sed -n '1,5w cobol/x' README.md"]:
            self.assertIsNotNone(guard.check(c), c)


if __name__ == "__main__":
    unittest.main()
