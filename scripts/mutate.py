"""Do the tests of the bank notice planted faults? (improvement plan 27; evaluation/blind/mutation/README.md)

Usage: uv run scripts/mutate.py control     public known changes: proves that the harness tells killed, equivalent, invalid and crashed apart
       uv run scripts/mutate.py run         the private faults; prints ids and counts, never what was changed
       uv run scripts/mutate.py task FOLDER  the same programs as a task to find the fault, under random names; the key stays private. No model is called
Works on the committed HEAD, in throwaway copies of the Python version of the bank. MVS, the real source and its data are not touched.
Exit: 0 as wanted (run: every fault noticed, control clean) | 2 not | 5 the private folder is not as sealed
"""
import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

from mflib import config, detection, evaluatorstore, jobs, legacyexport, mutants

CONTROLS = config.REPO / "evaluation/blind/mutation/controls.json"
PRIVATE = evaluatorstore.PRIVATE / "mutants-1/recipes.json"
RECORDS = evaluatorstore.PRIVATE / "runs"


def line(result: dict) -> str:
    noticed = f"noticed by {len(result['targeted'])} targeted and {len(result['existing'])} existing cases of {result['cases']}" if "cases" in result else result["reason"]
    return f"{result['id']:4} {result['kind']:10} {result['status']:10} {noticed}" + {True: ", as predicted", False: ", NOT AS PREDICTED", None: ""}[result.get("as_predicted")]


def task(recipes: list[dict], commit: str, folder: Path) -> int:
    if folder is None or folder.exists() or config.REPO in folder.resolve().parents:
        print("refused: name a new folder outside the repository", file=sys.stderr)
        return jobs.USAGE
    try:
        key = detection.prepare(recipes, commit, folder)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)  # without its key it is of no use
        raise
    (RECORDS / f"detection-key-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps({"commit": commit, "key": key}, indent=1) + "\n")
    print(f"{len(key)} programs in {folder}; instructions: {detection.PROMPT.relative_to(config.REPO)}")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "run", "task"])
    ap.add_argument("folder", nargs="?", type=Path)
    a = ap.parse_args()
    private = a.action != "control"
    if private and (found := evaluatorstore.problems()):
        print(*found, sep="\n", file=sys.stderr)
        return jobs.USAGE
    recipes = json.loads((PRIVATE if private else CONTROLS).read_text())["recipes"]
    commit = legacyexport.git("rev-parse", "HEAD").decode().strip()
    if a.action == "task":
        return task(recipes, commit, a.folder)
    results = mutants.run_all(recipes, commit)
    total = mutants.score(results)
    print(f"commit {commit}", *map(line, results), json.dumps(total), sep="\n")
    record = {"commit": commit, "results": results, "score": total}
    if not private:
        return jobs.OK if all(r["status"] == w["wanted"] for r, w in zip(results, recipes)) else jobs.FAILED
    os.umask(0o077)
    (RECORDS / f"mutants-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps(record, indent=1) + "\n")
    good = total["sound"] and total["killed"] == total["faults"] and all(r["status"] == "survived" for r in results if r["kind"] == "equivalent") and all(r.get("as_predicted") is not False for r in results)
    return jobs.OK if good else jobs.FAILED


if __name__ == "__main__":
    sys.exit(main())
