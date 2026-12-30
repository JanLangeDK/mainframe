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
NO_REPORT = {"BKBKUP", "BKREST", "BKCOMIT", "BKFIXV"}  # jobs that print no report by design; their RC is the result
REFUSED_RC = 16  # a guard refused the job before its report step (BR-O05)
FIELDS = ("max_rc", "abends")  # compared for every job


class Refused(Exception):
    pass


def normalise(text: str) -> str:
    return "".join(line.rstrip() + "\n" for line in text.splitlines())


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_name(index: int, job: str) -> str:
    return f"{index:02d}-{job}.txt"


def capture(result: dict, source: str, out: Path = CANDIDATES) -> Path:
    """Write one verified case's jobs (order, highest RC) and reports as a candidate set; returns its directory.
    Jobs that print no report by design (BKBKUP, BKREST, BKCOMIT, BKFIXV) or were refused by a guard are recorded with file None."""
    if not result.get("ok"):
        raise Refused(f"{result['case']}: run not verified")
    if result["commit"].endswith("-dirty"):
        raise Refused(f"{result['case']}: run used uncommitted code ({result['commit']})")
    target = out / result["case"]
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    jobs = [capture_job(target, i, r) for i, r in enumerate(result["reports"], 1)]
    manifest = {"case": result["case"], "commit": result["commit"], "source": source, "jobs": jobs}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return target


def capture_job(target: Path, index: int, r: dict) -> dict:
    """Manifest entry for one job; its normalised report (if any) is written into target."""
    entry = {"job": r["job"], "number": r["number"], "max_rc": r["max_rc"], "abends": r["abends"],
             "file": None, "sha256": None}
    if not r["report"] and r["job"] not in NO_REPORT and not r["abends"] and r["max_rc"] != REFUSED_RC:
        raise Refused(f"job {index} {r['job']} produced no report")
    if r["report"]:
        entry["file"] = file_name(index, r["job"])
        (target / entry["file"]).write_text(normalise(Path(r["report"]).read_text()))
        entry["sha256"] = digest(target / entry["file"])
    return entry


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
    """Differences against the golden master (empty = match), None when the case has no golden master.
    Checked: job sequence, each job's highest RC, each report's text."""
    manifest = golden / case / "manifest.json"
    if not manifest.exists():
        return None
    want = json.loads(manifest.read_text())["jobs"]
    problems = []
    if [w["job"] for w in want] != [r["job"] for r in reports]:
        problems.append(f"jobs {[r['job'] for r in reports]} != golden {[w['job'] for w in want]}")
    for n, (w, r) in enumerate(zip(want, reports), 1):
        problems += [f"job {n} {w['job']}: {f} {r[f]}, golden {w[f]}" for f in FIELDS if w[f] != r[f]]
        got = normalise(Path(r["report"]).read_text()) if r["report"] else None
        expected = (golden / case / w["file"]).read_text() if w["file"] else None
        if got != expected:
            problems.append(f"job {n} {w['job']}: report differs from the golden master")
    return problems
