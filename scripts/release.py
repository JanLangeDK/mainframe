"""Release evidence that can be checked from GitHub alone: docs/releases/<name>.json (format: docs/releases/README.md).

Usage: uv run scripts/release.py create NAME --acceptance results/acceptance/TIME --review docs/qa/FILE.md --verdict "PASS" [--qa-run results/qa/RUN ...] [--open "finding" ...]
       uv run scripts/release.py verify [NAME]     offline: no MVS, no passwords; default all manifests
create reads the logs of an acceptance run of the committed source and records what MVS reported; the logs themselves stay on the Mac,
the manifest has their checksums. Only a complete run counts. verify compares the expected results named in the manifest with those of its commit, and the
review with its checksum. It cannot see whether a return code, a log checksum or the commit itself was edited: for that, trust the commit that added the file.
Exit: 0 ok | 2 a manifest is wrong | 5 refused
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import acceptance
from mflib import config, jobs, secrets

RELEASES = config.REPO / "docs" / "releases"
FIXTURES = ("tests/golden", "tests/banking", "tests/online", "tests/equivalence", "tests/cases")  # expected results; a release is only as good as these
JOB = re.compile(r"^JOB (\S+) \(JES2 job (\d+)\) -> (.+)$", re.M)
REGRESSION = re.compile(r"^(PASS|FAIL)\s+(\S+)\s+job=(\d+)", re.M)  # scripts/regress.py
ALL_SUITES = {acceptance.suite_name(args) for args in [*acceptance.MVS, *acceptance.LOCAL]}
FIELDS = {"format", "name", "created", "commit", "environment", "scope", "suites", "fixtures", "qa", "qa_runs", "open_findings"}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=config.REPO, capture_output=True, check=True).stdout


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fixtures(commit: str) -> dict[str, str]:
    """Path -> checksum of every expected-result file as it is in `commit`."""
    names = git("ls-tree", "-r", "-z", "--name-only", commit, "--", *FIXTURES).decode().split("\0")
    return {name: sha256(git("show", f"{commit}:{name}")) for name in names if name}


def suite(name: str, result: dict, folder: Path) -> dict:
    log = folder / f"{name.replace(' ', '_').replace('/', '-')}.log"
    text = log.read_text()
    found = [f"{job} {number} {verdict}" for job, number, verdict in JOB.findall(text)] + [f"{case} {number} {verdict}" for verdict, case, number in REGRESSION.findall(text)]
    if result["where"] != "Mac" and not found:
        raise ValueError(f"no MVS job in {log}")
    return {"exit": result["exit"], "where": "Mac, offline" if result["where"] == "Mac" else f"MVS, staging {result['where']}",
            "jobs": found, "log_sha256": sha256(log.read_bytes())}


def create(name: str, folder: Path, review: Path, verdict: str, qa_runs: list[Path], open_findings: list[str]) -> int:
    summary = json.loads((folder / "summary.json").read_text())
    if summary["commit"].endswith("-dirty") or any(s["exit"] for s in summary["suites"].values()):
        print("refused: the acceptance run used uncommitted code or has failures", file=sys.stderr)
        return jobs.USAGE
    if missing := ALL_SUITES ^ summary["suites"].keys():
        print(f"refused: not the complete acceptance suite: {sorted(missing)}", file=sys.stderr)
        return jobs.USAGE
    commit = git("rev-parse", summary["commit"]).decode().strip()
    reports = [json.loads((run / "report.json").read_text()) for run in qa_runs]
    if not verdict.startswith("PASS") or any((r["commit"], r["verdict"]) != (commit, "PASS") for r in reports):
        print("refused: the review or a QA run did not pass, or a QA run is of another commit", file=sys.stderr)
        return jobs.USAGE
    manifest = {"format": 1, "name": name, "created": time.strftime("%Y-%m-%d"), "commit": commit, "environment": summary["environment"],
                "scope": "recorded evidence of a run on the owner's Mac; an offline check of this file does not run MVS",
                "suites": {s: suite(s, r, folder) for s, r in sorted(summary["suites"].items())}, "fixtures": fixtures(commit),
                "qa": {"file": str(review), "sha256": sha256((config.REPO / review).read_bytes()), "verdict": verdict},
                "qa_runs": reports, "open_findings": open_findings}
    text = json.dumps(manifest, indent=1) + "\n"
    if found := secrets.find(text):
        print(f"refused: looks like a secret: {found}", file=sys.stderr)
        return jobs.USAGE
    RELEASES.mkdir(exist_ok=True)
    (RELEASES / f"{name}.json").write_text(text)
    print(f"docs/releases/{name}.json  commit {commit[:7]}  {len(manifest['suites'])} suites  {len(manifest['fixtures'])} fixtures")
    return jobs.OK


def problems(manifest: dict) -> list[str]:
    """What is wrong with a manifest, seen from the repository only."""
    if set(manifest) != FIELDS or manifest["format"] != 1:
        return [f"fields {sorted(set(manifest) ^ FIELDS)} missing or unknown, or another format"]
    if subprocess.run(["git", "merge-base", "--is-ancestor", manifest["commit"], "HEAD"], cwd=config.REPO, capture_output=True).returncode:
        return [f"commit {manifest['commit']} is not in the history of this branch"]
    now, want = fixtures(manifest["commit"]), manifest["fixtures"]
    found = [f"{path}: checksum differs from the tested one" for path in sorted(now.keys() | want.keys()) if now.get(path) != want.get(path)]
    if not manifest["suites"] or not manifest["qa"]["verdict"].startswith("PASS"):
        found.append("no suites, or the review did not pass")
    found += [f"QA run of another commit or not passed: {r['check']}" for r in manifest["qa_runs"] if (r["commit"], r["verdict"]) != (manifest["commit"], "PASS")]
    found += [f"suite failed: {name}" for name, s in manifest["suites"].items() if s["exit"]]
    review = config.REPO / manifest["qa"]["file"]
    if not review.exists() or sha256(review.read_bytes()) != manifest["qa"]["sha256"]:
        found.append(f"{manifest['qa']['file']}: not the review of this release")
    return found


def verify(names: list[str]) -> int:
    """Offline check of the named manifests (default: all)."""
    bad = 0
    for path in [RELEASES / f"{n}.json" for n in names] or sorted(RELEASES.glob("*.json")):
        manifest = json.loads(path.read_text())
        found = problems(manifest)
        bad += bool(found)
        later = [] if found else sorted(k for k, v in (fixtures("HEAD").items() ^ manifest["fixtures"].items()))
        print(f"{'WRONG' if found else 'ok   '} {path.stem}  commit {manifest.get('commit', '?')[:7]}" + "".join(f"\n      {f}" for f in found)
              + (f"\n      expected results changed since this release: {len(set(later))}" if later else ""))
    return jobs.FAILED if bad else jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["create", "verify"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--acceptance", type=Path)
    ap.add_argument("--review", type=Path)
    ap.add_argument("--verdict")
    ap.add_argument("--qa-run", action="append", default=[], type=Path, help="folder of a confined QA run (scripts/qarun.py) of this release")
    ap.add_argument("--open", action="append", default=[])
    a = ap.parse_args()
    if a.action == "verify":
        return verify([a.name] if a.name else [])
    if not (a.name and a.acceptance and a.review and a.verdict):
        ap.error("create needs NAME, --acceptance, --review and --verdict")
    return create(a.name, a.acceptance, a.review, a.verdict, a.qa_run, a.open)


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
