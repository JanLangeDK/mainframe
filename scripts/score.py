"""Scores a discovery answer by the frozen rubric (improvement plan 26; evaluation/blind/scoring/RUBRIC.md).

Usage: uv run scripts/score.py control            the written controls in evaluation/blind/scoring/controls.json
       uv run scripts/score.py compare ONE TWO    where two maps of the recorded run differ (ids only)
       uv run scripts/score.py run MAP            the scorecard of the recorded run
Maps, atoms and answer lie in ~/mainframe/evaluator-private. Only counts and ids are printed.
Exit: 0 ok | 2 a control or a map is wrong | 5 the private folder is not as sealed
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from mflib import config, evaluatorstore, jobs, scoring

SCORING = evaluatorstore.PRIVATE / "scoring-1"
MAPS = evaluatorstore.PRIVATE / "runs" / "maps-1"
CONTROLS = config.REPO / "evaluation/blind/scoring/controls.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def control() -> int:
    data, failed = load(CONTROLS), 0
    for case in data["cases"]:
        wrong = scoring.problems(case["map"], case["answer"], data["atoms"])
        result = {} if wrong else scoring.score(case["map"], case["answer"], data["atoms"])
        differing = {k: v for k, v in case["expected"].items() if wrong or not same(result[k.split(".")[0]][k.split(".")[1]], v)}
        failed += bool(wrong or differing)
        print(f"{'FAIL' if wrong or differing else 'ok  '} {case['name']}", *wrong, differing or "")
    return jobs.FAILED if failed else jobs.OK


def same(found, expected) -> bool:
    return found == expected if None in (found, expected) else abs(found - expected) < 0.0005


def recorded(maps: list[dict]) -> tuple[dict, list[dict]]:
    """The answer that all the maps name, and the atoms."""
    run, = {m["answer"] for m in maps}
    return load(evaluatorstore.PRIVATE / "runs" / Path(run).name / "findings.json"), load(SCORING / "atoms.json")["atoms"]


def checksums(names: list[str]) -> dict:
    return {Path(n).name: hashlib.sha256((MAPS / Path(n).name).read_bytes()).hexdigest() for n in names}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "compare", "run"])
    ap.add_argument("maps", nargs="*", help="names of files in the private folder runs/maps-1")
    a = ap.parse_args()
    if a.action == "control":
        return control()
    if found := evaluatorstore.problems():
        print(*found, sep="\n", file=sys.stderr)
        return jobs.USAGE
    maps = [load(MAPS / Path(name).name) for name in a.maps]
    answer, atoms = recorded(maps)
    if wrong := [f"map {i}: {p}" for i, m in enumerate(maps, 1) for p in scoring.problems(m, answer, atoms)]:
        print(*wrong, sep="\n")
        return jobs.FAILED
    if a.action == "compare":
        found = scoring.differences(*maps, atoms)
        print(f"{len(found)} differences:", *found)
    else:
        print(json.dumps({"answer": maps[0]["answer"], "maps_sha256": checksums(a.maps)} | scoring.score(maps[0], answer, atoms), indent=1))
    return jobs.OK


if __name__ == "__main__":
    sys.exit(main())
