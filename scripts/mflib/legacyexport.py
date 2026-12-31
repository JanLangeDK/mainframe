"""The bank's source as somebody finds it who has nothing else: COBOL, copybooks, JCL and screen maps of one commit, without comments.

The comments of this repository state the requirements ("BR-P05: ..."), so an export with comments would not be undocumented. A comment becomes an empty
comment line: line numbers stay those of the original. Rule numbers in printed messages would lead to the same documents; they become MSG001, MSG002, ... of
the same length, the same number everywhere. What is exported stands in evaluation/blind/manifest.json; everything not named there stays out.
"""
import functools
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path

from . import config

BLIND = config.REPO / "evaluation" / "blind"
MANIFEST = BLIND / "manifest.json"
INVENTORY = "INVENTORY.txt"
ALLOWED = re.compile(r"banking/(?:online/)?(?:cobol/\w+\.cbl|copybooks/\w+\.cpy|jcl/\w+\.jcl|bms/\w+\.bms)")
COMMENT = {".cbl": re.compile(r"^(.{6}[*/]).*"), ".cpy": re.compile(r"^(.{6}[*/]).*"), ".jcl": re.compile(r"^(//\*).*"), ".bms": re.compile(r"^(\*).*")}
GIVES_AWAY = re.compile(r"\bBR-[A-Z]?\d|\bD-\d{3}\b|requirement|specification|github|claude|lange|\bplan \d|\.(?:md|py)\b|modernization", re.I)
RULE_NUMBER = re.compile(r"\bBR-[A-Z]\d\d\b")
TOOL, NEUTRAL = "OBANK.PY", "OPERATOR"  # a screen names the command of this repository; same length
LEFT_OUT = ["banking/jcl/BKFIXV.jcl"]  # injects a fault for a test; without its comment it would look like a job of the bank
FIXED_TIME = 0
Holdout = tuple[tuple[str, str], ...]  # files that a private variation puts in place of the public ones: ((name, text), ...)


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=config.REPO, capture_output=True, check=True).stdout


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def without_comments(name: str, text: str) -> tuple[str, list[str]]:
    """(the source with empty comments, the removed texts)."""
    pattern, lines, removed = COMMENT[Path(name).suffix], [], []
    for line in text.split("\n"):
        if found := pattern.match(line):
            removed.append(line[len(found[1]):].strip(" *"))
            line = found[1]
        lines.append(line)
    return "\n".join(lines), [r for r in removed if r]


def sources(commit: str, holdout: Holdout = ()) -> dict[str, str]:
    names = git("ls-tree", "-r", "--name-only", commit, "banking").decode().split()
    return {n: git("show", f"{commit}:{n}").decode() for n in names if ALLOWED.fullmatch(n) and n not in LEFT_OUT} | dict(holdout)


def inventory(files: dict[str, str], metadata: dict) -> str:
    listed = "\n".join(f"{n}  {text.count(chr(10))} lines" for n, text in sorted(files.items()))
    return f"All that is left of the system. Files, then what is known about them.\n\n{listed}\n\n{json.dumps(metadata, indent=1)}\n"


@functools.cache
def build(commit: str, holdout: Holdout = ()) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """(files of the export, their originals, every removed comment)."""
    originals = sources(commit, holdout)
    done = {n: without_comments(n, text) for n, text in originals.items()}
    numbers = sorted({m for text, _ in done.values() for m in RULE_NUMBER.findall(text)})
    files = {n: RULE_NUMBER.sub(lambda m: f"MSG{numbers.index(m[0]) + 1:03}", text).replace(TOOL, NEUTRAL) for n, (text, _) in done.items()}
    files[INVENTORY] = inventory(files, json.loads((BLIND / "metadata.json").read_text()))
    return files, originals, [r for _, removed in done.values() for r in removed]


def total(hashes: dict[str, str]) -> str:
    return sha256("".join(f"{h}  {n}\n" for n, h in sorted(hashes.items())).encode())


def freeze(commit: str, release: str, holdout: Holdout = ()) -> dict:
    files, originals, removed = build(commit, holdout)
    hashes = {n: sha256(text.encode()) for n, text in files.items()}
    return {"format": 1, "source_commit": commit, "release": release, "mode": "source only; running anything is not possible",
            "files": {n: {"source_sha256": sha256(originals[n].encode()) if n in originals else None, "export_sha256": h} for n, h in sorted(hashes.items())},
            "comments_removed": len(removed), "export_sha256": total(hashes)}


def write(folder: Path, commit: str, holdout: Holdout = ()) -> None:
    """A new folder with only the export: no repository, no links, read-only, the same times in every copy."""
    files, _, _ = build(commit, holdout)
    folder.mkdir(mode=0o700)
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        path.chmod(0o400)
    for path in sorted(folder.rglob("*"), reverse=True):
        os.utime(path, (FIXED_TIME, FIXED_TIME))
        if path.is_dir():
            path.chmod(0o500)
    folder.chmod(0o500)


def problems(folder: Path, manifest: dict) -> list[str]:
    """Everything in which the folder is not exactly the frozen export."""
    want, found, have = manifest["files"], [], {}
    for path in sorted(folder.rglob("*")):
        name, mode = str(path.relative_to(folder)), path.lstat().st_mode
        if stat.S_ISDIR(mode):
            if not any(n.startswith(name + "/") for n in want):
                found.append(f"{name}: folder not in the manifest")
        elif not stat.S_ISREG(mode) or path.lstat().st_nlink != 1:
            found.append(f"{name}: a link or special file")
        else:
            have[name] = sha256(path.read_bytes())
            if mode & 0o222:
                found.append(f"{name}: can be written")
    found += [f"{n}: not in the manifest" for n in sorted(have.keys() - want.keys())] + [f"{n}: missing" for n in sorted(want.keys() - have.keys())]
    found += [f"{n}: content differs" for n in sorted(have.keys() & want.keys()) if have[n] != want[n]["export_sha256"]]
    return found


def remains(commit: str, holdout: Holdout = ()) -> list[str]:
    """Removed comments that are still readable somewhere in the export, and words that point to the documents."""
    files, _, removed = build(commit, holdout)
    everything = "\n".join(files.values())
    found = [f"comment still there: {r}" for r in sorted(set(removed)) if len(r) > 15 and r in everything]
    return found + [f"{n}:{text.count(chr(10), 0, m.start()) + 1}: {m[0]}" for n, text in files.items() if n != INVENTORY for m in GIVES_AWAY.finditer(text)]


def remove(folder: Path) -> None:
    """Deletes an export again; its folders are read-only."""
    for path in [folder, *folder.rglob("*")]:
        if path.is_dir() and not path.is_symlink():
            path.chmod(0o700)
    for path in sorted(folder.rglob("*"), reverse=True):
        path.rmdir() if path.is_dir() and not path.is_symlink() else path.unlink()
    folder.rmdir()
