"""Source trees of an evaluation run: the agent's sandbox and the clean tree the checks run in.

The sandbox is an export of the base commit without evaluation/, after the task's setup, as the only commit of a new
repository. The check tree is extracted from an archive of that start commit taken before the agent starts; only the
paths the task allows to change are copied into it, so nothing else the agent did can influence a check.
"""
import re
import shutil
import subprocess
from pathlib import Path

from . import config

ABOUT_EVALUATION = re.compile(r"^##+ [^\n]*Phase [GH].*?(?=^##|\Z)|^- (Phase [GH]|\*\*D-02[01]).*?(?=^- |^#|\Z)", re.S | re.M)
EXCLUDED = ["evaluation"]  # task data, reference solutions and checkers stay outside the agent's tree
EVALUATION_TESTS = ["blind", "discover", "mutants", "score", "roles", "evalvariants"]
UNCHECKED = ["results/", "scratch/", "EVAL-QA.md"]  # evidence, the agent's working files, the QA variant's report
GIT_ID = ["-c", "user.name=evaluate", "-c", "user.email=evaluate@localhost"]


def git(*args: str, cwd: Path = config.REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def export(base: str, tree: Path) -> None:
    tree.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", base], cwd=config.REPO, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tree)], input=archive, check=True)
    for p in EXCLUDED:
        shutil.rmtree(tree / p, ignore_errors=True)
    for name in EVALUATION_TESTS:  # they need evaluation/, and describe its experiments
        (tree / "tests/unit" / f"test_{name}.py").unlink(missing_ok=True)
    for doc in (tree / "docs").glob("*.md"):  # sections about the evaluation itself: tasks, checks, open work
        doc.write_text(ABOUT_EVALUATION.sub("", doc.read_text()))


def commit_all(tree: Path, message: str) -> tuple[str, str]:
    """New repository with the tree's content as its only commit: (commit, tree hash)."""
    git("init", "-q", cwd=tree)
    git("add", "-A", cwd=tree)
    git(*GIT_ID, "commit", "-q", "-m", message, cwd=tree)
    return git("rev-parse", "HEAD", cwd=tree), git("rev-parse", "HEAD^{tree}", cwd=tree)


def clean_copy(archive: Path, tree: Path) -> str:
    """The start state from its archive, in a repository of its own; returns its tree hash."""
    tree.mkdir(parents=True)
    subprocess.run(["tar", "-xf", str(archive), "-C", str(tree)], check=True)
    return commit_all(tree, "check tree")[1]


def matches(path: str, patterns: list[str]) -> bool:
    """A pattern ending in "/" is a folder, anything else one file."""
    return any(path.startswith(p) if p.endswith("/") else path == p for p in patterns)


def changes(sandbox: Path, checks: Path) -> tuple[list[str], str]:
    """(changed files, diff) of the sandbox against the start state. Uses the check tree's repository: the agent's own
    .git (excludes, index, history) is not consulted."""
    def outer(*args: str) -> str:
        return git(f"--git-dir={checks}/.git", f"--work-tree={sandbox}", *args, cwd=sandbox)
    outer("add", "-A")
    names = outer("diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
    diff = outer("diff", "--cached", "--no-renames", "HEAD", "--", ".", ":!results", ":!scratch", ":!EVAL-QA.md")
    git("reset", "-q", "--hard", cwd=checks)
    return [n for n in names if n and not matches(n, UNCHECKED)], diff


def overlay(sandbox: Path, checks: Path, files: list[str]) -> None:
    """Apply the agent's version of `files` (deletions included) to the check tree."""
    for f in files:
        src, dst = sandbox / f, checks / f
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        else:
            dst.unlink(missing_ok=True)


def split_changes(sandbox: Path, files: list[str], allowed: list[str]) -> tuple[list[str], list[str]]:
    """(files the task allows to change, all others). A symbolic link is never allowed: it could point anywhere."""
    good = [f for f in files if matches(f, allowed) and not (sandbox / f).is_symlink()]
    return good, [f for f in files if f not in good]
