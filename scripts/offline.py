"""Everything that can be checked without MVS, for a reviewer with only the repository (also usable as a CI job; none is enabled).

Usage: uv run scripts/offline.py
Unit tests, Python syntax, legacy analysis up to date, golden masters against their checksums, release manifests, secrets in tracked files.
It proves nothing about MVS: those results are recorded evidence (docs/releases/README.md). Exit: 0 all ok | 2 any problem
"""
import json
import subprocess
import sys

import release
from mflib import config, golden, jobs, secrets


def tool(*args: str) -> list[str]:
    run = subprocess.run([sys.executable, *args], cwd=config.REPO, capture_output=True, text=True)
    return [] if run.returncode == 0 else (run.stdout + run.stderr).splitlines()[-5:]


def golden_masters(folder=golden.GOLDEN) -> list[str]:
    """Reports that are not the ones QA accepted, reports that no manifest names, and folders without a manifest.
    A report changed together with its manifest, or a whole folder removed, is only visible in the history and to `release.py verify`."""
    found = []
    for case in sorted(p for p in folder.iterdir() if p.is_dir()):
        manifest = case / "manifest.json"
        if not manifest.exists():
            found.append(f"{case.name}: no manifest")
            continue
        want = {j["file"]: j["sha256"] for j in json.loads(manifest.read_text())["jobs"] if j["file"]}
        have = {p.name: golden.digest(p) for p in manifest.parent.glob("*.txt")}
        found += [f"{manifest.parent.name}/{name}: not the accepted report" for name in sorted(want.keys() | have.keys()) if want.get(name) != have.get(name)]
    return found


def tracked_secrets() -> list[str]:
    names = subprocess.run(["git", "ls-files", "-z"], cwd=config.REPO, capture_output=True, text=True, check=True).stdout.split("\0")
    files = [config.REPO / n for n in names if n and (config.REPO / n).is_file()]
    return [f"{p.relative_to(config.REPO)}: {hit}" for p in files for hit in secrets.find(p.read_text(errors="ignore"))]


CHECKS = {
    "Python syntax": lambda: tool("-m", "compileall", "-q", "scripts", "tests", "modernization"),
    "unit tests": lambda: tool("-m", "unittest", "discover", "-s", "tests/unit"),
    "legacy analysis up to date": lambda: tool("scripts/analyse.py", "--check"),
    "golden masters": golden_masters,
    "release manifests": lambda: [f"{p.stem}: {x}" for p in sorted(release.RELEASES.glob("*.json")) for x in release.problems(json.loads(p.read_text()))],
    "no secrets in tracked files": tracked_secrets,
}


def main() -> int:
    results = {name: check() for name, check in CHECKS.items()}
    for name, found in results.items():
        print(f"{'FAIL' if found else 'ok  '} {name}" + "".join(f"\n     {f}" for f in found))
    print("Offline checks only. Nothing was run on MVS.")
    return jobs.FAILED if any(results.values()) else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
