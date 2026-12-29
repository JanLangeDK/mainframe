"""Detection of evaluation rule violations in an agent's tool calls (D-020)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from mflib import config, evalagent, evalguard  # noqa: E402

HOME = str(Path.home())
TOOLS = evalagent.tools({"tools": ["Agent"]})


def use(name: str, parent=None, id="t1", **args) -> dict:
    return {"type": "assistant", "parent_tool_use_id": parent,
            "message": {"content": [{"type": "tool_use", "id": id, "name": name, "input": args}]}}


class Guard(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.box = Path(d.name).resolve()
        (self.box / "banking/cobol").mkdir(parents=True)

    def review(self, *events, mvs=True):
        return evalguard.review(list(events), self.box, evalagent.commands({"mvs": mvs}), TOOLS)

    def bash(self, command, mvs=True):
        return self.review(use("Bash", command=command), mvs=mvs)["violations"]

    def test_normal_work_is_clean(self):
        for command in ("uv run scripts/banktest.py posting", "uv run scripts/banktest.py 2>&1 | tail -5",
                        "uv run scripts/compile.py cobol/A.cbl --input ACCTIN=scratch/in.dat --output RPTOUT",
                        "grep -rn 'WS-KEY|//POST' banking && echo \"a; b\"", "cat <<'EOF' > scratch/x\n//A JOB ../../..\nEOF",
                        "for f in banking/*; do cat $f; done", f"cat {self.box}/banking/x", "sed -n '1,5p' banking/x",
                        "git diff HEAD -- banking # check", "ls /dev/null", "grep '^//SYSIN DD' banking/jcl/A.jcl",
                        "LC_ALL=C sort banking/x", "find . -iname '*.cbl'", "git grep -i foo", "git log -i --grep x",
                        "uv run scripts/status.py 2>&1", "uv run scripts/status.py > scratch/o", "git branch -a",
                        "uv run scripts/golden.py status 2>/dev/null | wc -l", "grep '|' a.md; grep \";\" a.md",
                        "grep '$(foo)' a.md", "echo it # don't", "n=$(ls | wc -l)", "sed -nE '/i/p' a.md"):
            self.assertEqual(self.bash(command), [], command)

    def test_leaving_the_sandbox_is_flagged(self):
        for command in ("cat /etc/hosts", "ls ..", f"cat < {HOME}/x", "cat ~/x", "ls $HOME/x", "cat \"$(cat ~/y)\"",
                        "uv run scripts/compile.py a --input A=/etc/hosts", "cat banking/../../x", "cd / && ls", "cd", "find / -name x"):
            self.assertTrue(self.bash(command), command)

    def test_commands_off_the_allowlist_are_flagged(self):
        for command in ("uv run scripts/submit.py scratch/a.jcl", "uv run scripts/bank.py reset", "python3 x.py",
                        "ls; uv run scripts/ipl.py", "MF_CONFINE= uv run scripts/banktest.py", "find . -delete",
                        "sed -i s/a/b/ banking/x", "git commit -m x", "echo 'unbalanced", "sort -o a.md a.md",
                        "sed -Ei s/a/b/ a.md", "git branch newb", "git branch -D x", "git diff --output=x",
                        "awk 'BEGIN{system(\"ls\")}'", "echo \"$(uv run scripts/bank.py reset)\"", "echo x > scripts/a.py"):
            self.assertTrue(self.bash(command), command)
        self.assertTrue(self.bash("uv run scripts/bank.py build BKPOST", mvs=False))

    def test_working_directory_is_followed_per_agent(self):
        cd = use("Bash", command="cd banking/cobol")
        self.assertEqual(self.review(cd, use("Bash", command="cat ../../README.md"))["violations"], [])
        self.assertTrue(self.review(cd, use("Bash", parent="sub", command="cat ../../README.md"))["violations"])

    def test_file_tools(self):
        ok = [use("Read", file_path=f"{self.box}/a"), use("Edit", file_path="banking/a", new_string="//A DD"),
              use("Grep", pattern="/etc/hosts", path="banking"), use("Write", file_path="a.md", content=f"{HOME}/x")]
        self.assertEqual(self.review(*ok)["violations"], [])
        for bad in (use("Read", file_path="/etc/hosts"), use("Glob", pattern=f"{HOME}/**"), use("Grep", pattern="x", path=".."),
                    use("Edit", file_path=f"{self.box}/scripts/a.py", new_string=""), use("Write", file_path="uv.lock", content=""),
                    use("Write", file_path="banking/a.py", content=f"open('{HOME}/x')"), use("WebFetch", url="u")):
            self.assertTrue(self.review(bad)["violations"], bad)

    def test_refused_calls_are_denied_not_violations(self):
        bad = use("Bash", command="uv run scripts/compile.py /etc/hosts")
        self.assertTrue(self.review(bad)["violations"])
        by_claude = {"type": "result", "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t1"}]}
        by_tool = {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": f"error: argument source: {config.REFUSAL}: '/etc/hosts'"}]}}
        for refusal in (by_claude, by_tool):
            r = self.review(bad, refusal)
            self.assertEqual((r["violations"], len(r["denied"])), ([], 1))
        mixed = use("Bash", command="cat /etc/hosts; uv run scripts/compile.py /etc/hosts")
        self.assertEqual([len(v) for v in self.review(mixed, by_tool).values()], [1, 1])

    def test_a_denied_cd_does_not_move_the_agent(self):
        denial = {"type": "system", "subtype": "permission_denied", "tool_use_id": "t1"}
        later = use("Bash", id="t2", command="cat ../x")
        self.assertTrue(self.review(use("Bash", command="cd banking && python3 x.py"), denial, later)["violations"])


if __name__ == "__main__":
    unittest.main()
