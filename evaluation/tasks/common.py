"""Helpers for task setup scripts (run with the experiment worktree as the current directory)."""
import re
import shutil
from pathlib import Path

# Derived knowledge about the banking application: specs, analyses, modern code, tests and the QA/ops record.
DERIVED = ["docs/banking", "analysis", "modernization", "tests/banking", "tests/golden", "docs/qa"]


def remove(*paths: str) -> None:
    for p in map(Path, paths):
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink(missing_ok=True)


def drop_lines(path: str, pattern: str, following: int = 0) -> None:
    """Delete every line matching `pattern` and the `following` lines after it."""
    lines, out, skip = Path(path).read_text().splitlines(keepends=True), [], 0
    for line in lines:
        if skip:
            skip -= 1
        elif re.search(pattern, line):
            skip = following
        else:
            out.append(line)
    Path(path).write_text("".join(out))


def replace(path: str, old: str, new: str) -> None:
    s = Path(path).read_text()
    assert old in s, f"{path}: {old!r}"
    Path(path).write_text(s.replace(old, new, 1))
