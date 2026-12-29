"""Golden masters: every report a banking test case produced on MVS, frozen after an independent QA review.

capture: verified run -> candidate set under results/golden-candidates/<case>/ (never into tests/golden).
accept:  candidate -> tests/golden/<case>/ only with a review file naming the case and the candidate digest;
         an existing golden master is never overwritten (a human removes it first, with a new review).
compare: produced reports vs the golden master, exact (trailing blanks ignored: the printer trims them).
"""
import hashlib
import json
import shutil
from pathlib import Path

from . import config

GOLDEN = config.REPO / "tests" / "golden"
CANDIDATES = config.RESULTS / "golden-candidates"


class Refused(Exception):
    pass


def normalise(text: str) -> str:
    return "".join(line.rstrip() + "\n" for line in text.splitlines())


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_name(index: int, job: str) -> str:
    return f"{index:02d}-{job}.txt"


def capture(result: dict, source: str, out: Path = CANDIDATES) -> Path:
    """Write one verified case's reports as a candidate set; returns its directory."""
    if not result.get("ok"):
        raise Refused(f"{result['case']}: run not verified")
    if result["commit"].endswith("-dirty"):
        raise Refused(f"{result['case']}: run used uncommitted code ({result['commit']})")
    missing = [r["job"] for r in result["reports"] if not r["report"]]
    if missing:
        raise Refused(f"{result['case']}: no report from {missing}")
    target = out / result["case"]
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    files = []
    for i, r in enumerate(result["reports"], 1):
        name = file_name(i, r["job"])
        (target / name).write_text(normalise(Path(r["report"]).read_text()))
        files.append({"file": name, "job": r["job"], "number": r["number"], "sha256": digest(target / name)})
    manifest = {"case": result["case"], "commit": result["commit"], "source": source, "files": files}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return target


def accept(case: str, review: Path, candidates: Path = CANDIDATES, golden: Path = GOLDEN) -> Path:
    """Promote a reviewed candidate. The review must name the case and the candidate manifest digest."""
    source, target = candidates / case, golden / case
    if target.exists():
        raise Refused(f"{case}: golden master exists; it is never overwritten (remove it by hand, with a new review)")
    manifest = source / "manifest.json"
    if not manifest.exists():
        raise Refused(f"{case}: no candidate in {source}")
    text, want = review.read_text(), digest(manifest)
    if case not in text or want not in text:
        raise Refused(f"{case}: review {review} does not name the case and candidate digest {want}")
    shutil.copytree(source, target)
    return target


def compare(case: str, reports: list[dict], golden: Path = GOLDEN) -> list[str] | None:
    """Differences against the golden master (empty = match), None when the case has no golden master."""
    manifest = golden / case / "manifest.json"
    if not manifest.exists():
        return None
    want = json.loads(manifest.read_text())["files"]
    problems = []
    if [f["job"] for f in want] != [r["job"] for r in reports]:
        problems.append(f"jobs {[r['job'] for r in reports]} != golden {[f['job'] for f in want]}")
    for f, r in zip(want, reports):
        got = normalise(Path(r["report"]).read_text()) if r["report"] else ""
        if got != (golden / case / f["file"]).read_text():
            problems.append(f"{f['file']} differs from the golden master")
    return problems
