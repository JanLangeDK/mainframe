"""The QA Bash guard must allow verification and block writes."""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "guard", Path(__file__).resolve().parents[2] / ".claude/hooks/qa_bash_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class Guard(unittest.TestCase):
    def test_allows(self):
        for c in ["uv run scripts/qarun.py HEAD offline", "uv run scripts/qarun.py 72298d6 online demo --copy c 2>&1 | tail -5",
                  "grep -n IKF results/jobs/X.txt", "git diff", "uv run scripts/release.py verify",
                  "cat cobol/PAYROLL.cbl | head -20", "sed -n 1,5p cobol/PAYROLL.cbl", "find results -name '*.json'"]:
            self.assertIsNone(guard.check(c), c)

    def test_tests_of_the_dotnet_bank_only_in_an_evaluation(self):
        tests = ["uv run scripts/equivalence.py --impl web 03-business-day", "uv run scripts/equivalence.py --impl dotnet | tail -3", "uv run scripts/webtest.py pages"]
        for c in tests:
            self.assertIsNotNone(guard.check(c), c)
        with mock.patch.object(guard, "IN_EVALUATION", True):
            for c in tests:
                self.assertIsNone(guard.check(c), c)
            for c in ["uv run scripts/equivalence.py", "uv run scripts/equivalence.py --impl kicks", "uv run scripts/banktest.py", "rm x"]:
                self.assertIsNotNone(guard.check(c), c)

    def test_allows_what_a_review_needs(self):
        for c in ["git -C /x/p12 log --oneline -3; git -C /x/p12 diff a b -- docs", "grep -rn 'FAIL\\|$x' results | sort | uniq -c | sort -rn | head -5", "sed -n '1,5p;9p' a",
                  "sed -n '/^def x/,/^def y/p' a", "grep -c PASS a && echo 'a > b; c & d'", "cat a\ncat b", "grep -n '# x' a", "sort a | uniq -cd", "sort -t, -k2,2nr a", "grep -A3 -rnE 'a|b' x", "find a -maxdepth 1 -type f -size +10", "ls results 2>/dev/null", "find . -name '*.txt' -newer a",
                  "uv run -q scripts/spool.py show BKPOST --number 12", "grep --include='*.cbl' -rn X cobol"]:
            self.assertIsNone(guard.check(c), c)

    def test_blocks(self):
        for c in ["rm -rf cobol", "echo x > cobol/PAYROLL.cbl", "sed -i '' s/a/b/ cobol/PAYROLL.cbl",
                  "uv run scripts/regress.py payroll", "uv run python -m unittest discover -s tests/unit", "uv run modernization/x.py",
                  "uv run scripts/release.py create X", "uv run scripts/submit.py x.jcl", "uv run scripts/probe.py", "uv run scripts/shutdown.py --confirm", "cp a b",
                  "cat x | tee cobol/y", "find . -delete", "python3 -c 'open(\"x\",\"w\")'", "ls; rm x",
                  "uv run scripts/console.py --force '/$PJES2'", "echo $(rm x)",
                  "sed -n 'w cobol/x' README.md", "sed -n '1,5w cobol/x' README.md"]:
            self.assertIsNotNone(guard.check(c), c)

    def test_blocks_ways_around_it(self):
        for c in ["cat x & uv run scripts/submit.py y.jcl", "diff <(rm x) y", "echo x 1> tests/a/expected.txt", "echo x 2> a", "sort -o a b", "sort -uo a b", "sort --output=a b",
                  "sort --compress-program=x a", "uniq a b", "uniq a ';'", "git diff --output=a", "git log --outp=a", "git -c core.pager=x log", "git -C a commit", "cd a; uv run scripts/status.py",
                  "cd a", "echo \"$(rm x)\"", "echo \"`rm x`\"", "sort -\"$A\"o a b", "sort {-o,a} b", "sort \\-o a b", "sort $'-o' a b", "awk '{print > \"x\"}' a", "file -C a", "cat a\nrm b",
                  "cat a\rrm b", "grep --pager='rm x' a", "grep --filter='*:rm x' a", "sed -n p -i a", "sed -n -e 1p -i a", "sed -n '1e rm x' a", "sed -n '/a/w x' a", "ls *(e:'rm x':)",
                  "X=1 uv run scripts/status.py", "uv run --with x scripts/status.py", "uv run scripts/../x.py", "uv run scripts/qarun.py HEAD offline ';' x", "uv run scripts/release.py verify x create",
                  "cat a |& rm b", "cat a &&& rm b", "cat 'a", "env rm x", "find . -execdir rm x ';'", "find . -fprint0 a",
                  "echo a # '\nuv run scripts/submit.py y.jcl #'", "cat a #b", "echo x | uniq - a", "uniq -- - a", "uniq a*", "uniq a", "sed -n '/\\/,/w x/p' a", "sed -n '/a/,/b\nw x/p' a",
                  "sed -n '/[/]/w x/p' a", "git -C results/qa/x/output log", "git -C /x/results/qa log", "git -C r* log", "git -C", "git -C a", "git -C RESULTS/qa/x log",
                  "find a -rm", "find a -exec+ x", "find a -fprintf b x", "grep -Q x a", "grep -@ x", "sort -no a b", "sort -k1o a b", "sort -T a b"]:
            self.assertIsNotNone(guard.check(c), c)


if __name__ == "__main__":
    unittest.main()
