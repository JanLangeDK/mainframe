"""Planted faults: one change in a throwaway copy of the committed repository, then the bank's own tests there (improvement plan 27).

A recipe: {"id", "kind": "fault"|"equivalent"|"control", "class", "file", "old", "new", "check", "predicts": [lines of a report, or a PROBLEM of the test program, that the changed program must show], "why"}.
`old` must occur exactly once. `predicts` is worked out by hand before the first run.
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config, modern

IMPLEMENTATION = "python-semantic"
SOURCE = "modernization/banking/python/semantic"
CHECKS = config.REPO / "evaluation/blind/mutation/checks"
LIMIT = 300
AT_ONCE = 3


class Invalid(Exception):
    """The recipe gives no program that can be judged."""


def copy(tree: Path, commit: str) -> None:
    """The committed files without history, and the targeted checks among the cases of the bank."""
    tree.mkdir()
    archive = subprocess.run(["git", "archive", commit], cwd=config.REPO, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tree)], input=archive, check=True)
    for check in sorted(p for p in (tree / CHECKS.relative_to(config.REPO)).iterdir() if p.is_dir()):
        check.rename(tree / "tests/banking" / f"targeted_{check.name}")


def plant(tree: Path, recipe: dict) -> int:
    """Makes the change; returns its line. The changed file must still compile."""
    if recipe["kind"] == "control":
        return 0
    path = tree / recipe["file"]
    if not path.resolve().is_relative_to(tree.resolve()) or not path.is_file():
        raise Invalid("the file is not in the copy")
    text = path.read_text()
    if text.count(recipe["old"]) != 1 or recipe["old"] == recipe["new"]:
        raise Invalid("the text to change does not occur exactly once")
    changed = text.replace(recipe["old"], recipe["new"])
    try:
        compile(changed, path.name, "exec")
    except SyntaxError:
        raise Invalid("does not compile") from None
    path.write_text(changed)
    return next(i for i, (a, b) in enumerate(zip(text.splitlines(), changed.splitlines() + [""]), 1) if a != b)


def limited(command: list[str], tree: Path, env: dict, limit: float) -> tuple[str, str]:
    """Output of a program; at the limit it is stopped together with everything it started."""
    p = subprocess.Popen(command, cwd=tree, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        return p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise


def test(tree: Path) -> tuple[list[dict], str]:
    """Every case of the bank on the copy: results and printed differences."""
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | {"MF_RESULTS": str(tree / "results")}
    printed, errors = limited([sys.executable, "scripts/banktest.py", "--impl", IMPLEMENTATION], tree, env, LIMIT)
    found = list((tree / "results/banktest" / IMPLEMENTATION).glob("*/results.json"))
    if len(found) != 1:
        raise RuntimeError(f"the test program gave no result: {errors[-300:]}")
    results, wanted = json.loads(found[0].read_text()), len(list((tree / "tests/banking").glob("*/case.json")))
    if len(results) != wanted:
        raise RuntimeError(f"{len(results)} of {wanted} cases were run")
    return results, printed


def judge(recipe: dict, results: list[dict], printed: str) -> dict:
    failed = [r["case"] for r in results if not r["ok"]]
    crashed = any(j["max_rc"] not in modern.CONTRACT_RCS for r in results for j in r["reports"]) or any("Traceback" in p for r in results for p in r["problems"])
    part = printed.split(f"== case {recipe['check']}\n")[-1].split("== case ")[0] if recipe.get("check") else printed  # the prediction is about one check
    shown = [line.strip() for line in part.splitlines()]
    shown = {line[1:] for line in shown if line.startswith("+")} | {line for line in shown if line.startswith("PROBLEM")}
    status = ("clean" if not failed else "flagged") if recipe["kind"] == "control" else "crashed" if crashed else "killed" if failed else "survived"
    return {"status": status, "cases": len(results), "targeted": [c for c in failed if c.startswith("targeted_")], "existing": [c for c in failed if not c.startswith("targeted_")],
            "as_predicted": all(line in shown for line in recipe["predicts"]) if recipe.get("predicts") else None}


def run(recipe: dict, commit: str) -> dict:
    """One recipe in a copy of its own, which is deleted afterwards."""
    name = {"id": recipe["id"], "kind": recipe["kind"], "class": recipe.get("class")}
    with tempfile.TemporaryDirectory(prefix="mutant-") as folder:
        tree = Path(folder) / "tree"
        try:
            copy(tree, commit)
            plant(tree, recipe)
            return name | judge(recipe, *test(tree))
        except Invalid as e:
            return name | {"status": "invalid", "reason": str(e)}
        except (RuntimeError, subprocess.SubprocessError) as e:
            return name | {"status": "harness error", "reason": f"{type(e).__name__}: {e}"[:300]}


def run_all(recipes: list[dict], commit: str) -> list[dict]:
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(lambda r: run(r, commit), recipes))


def score(results: list[dict]) -> dict:
    """The score counts faults that could be judged. Without a clean control nothing is judged at all."""
    of = lambda kind: Counter(r["status"] for r in results if r["kind"] == kind)  # noqa: E731
    faults, same, controls = of("fault"), of("equivalent"), of("control")
    judged = faults["killed"] + faults["survived"]
    sound = controls["clean"] > 0 and controls["clean"] == sum(controls.values())
    return {"faults": sum(faults.values()), "killed": faults["killed"], "survived": faults["survived"], "crashed": faults["crashed"], "invalid": faults["invalid"], "harness_errors": sum(r["status"] == "harness error" for r in results),
            "mutation_score": faults["killed"] / judged if judged and sound else None, "killed_by_targeted_check": sum(r["kind"] == "fault" and r["status"] == "killed" and bool(r["targeted"]) for r in results),
            "equivalent": sum(same.values()), "equivalent_but_noticed": same["killed"] + same["crashed"], "controls": sum(controls.values()), "controls_flagged": controls["flagged"], "sound": sound}
