"""The evaluator's private folder outside this repository: reference rules, holdouts, keys. Only its checksum is public (evaluation/blind/private.json).

No function here returns or prints what is in it. Every holdout holds a random value, so that nobody can find its content by trying checksums.
"""
import hashlib
import json
import os
from pathlib import Path

from . import config

PRIVATE = Path(os.environ.get("MF_PRIVATE", Path.home() / "mainframe" / "evaluator-private"))
SEAL = config.REPO / "evaluation" / "blind" / "private.json"


def digest() -> tuple[int, str]:
    files = sorted(p for p in PRIVATE.rglob("*") if p.is_file() and p.relative_to(PRIVATE).parts[0] != "runs")  # runs are added later
    listed = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PRIVATE)}\n" for p in files)
    return len(files), hashlib.sha256(listed.encode()).hexdigest()


def seal() -> None:
    count, total = digest()
    SEAL.write_text(json.dumps({"files": count, "sha256": total}, indent=1) + "\n")


def in_repository() -> bool:
    return any((p / ".git").exists() for p in (PRIVATE, *PRIVATE.resolve().parents))


def problems() -> list[str]:
    if not PRIVATE.is_dir():
        return ["the private folder does not exist on this computer"]
    found = [f"entry {i} is open to other users" for i, p in enumerate([PRIVATE, *sorted(PRIVATE.rglob("*"))]) if p.lstat().st_mode & 0o077]
    if list(PRIVATE.glob("probe-*.txt")):
        found.append("a mark of an interrupted probe was left there: delete probe-*.txt")
    want = json.loads(SEAL.read_text())
    if digest() != (want["files"], want["sha256"]):
        found.append("the content is not what was sealed")
    if in_repository():
        found.append("the folder lies in a git repository")
    return found
