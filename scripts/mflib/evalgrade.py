"""Grading of evaluation runs by a reader who does not know the variant: blind folders, and grades checked against evaluation/rubric.json."""
import json
import random
import shutil
from pathlib import Path

from . import config, evalmetrics

RUBRIC = config.REPO / "evaluation" / "rubric.json"
EVAL = config.RESULTS / "eval"
BLIND = config.RESULTS / "eval-blind"


def final_report(stdout: str) -> str:
    """The agent's last message to the user."""
    return next((str(e.get("result", "")) for e in reversed(evalmetrics.events(stdout)) if e.get("type") == "result"), "")


def blind(names: list[str], target: Path = BLIND) -> Path:
    """Copies what a grader needs of each run under a letter, in random order. Which is which stands in a file outside the folder a
    grader gets."""
    shutil.rmtree(target, ignore_errors=True)
    order = random.sample(names, len(names))
    for letter, name in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", order, strict=False):
        run, folder = EVAL / name, target / letter
        folder.mkdir(parents=True)
        record = json.loads((run / "run.json").read_text())
        shutil.copy(run / "diff.patch", folder)
        (folder / "report.md").write_text(final_report((run / "agent.stdout").read_text()) + "\n")
        (folder / "checks.json").write_text(json.dumps({"task": record["task"]["id"], "checks": record.get("checks")}, indent=1) + "\n")
    target.with_name(target.name + "-key.json").write_text(json.dumps(dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", order)), indent=1) + "\n")
    return target


def problems(grade: dict, rubric: dict) -> list[str]:
    """What is wrong with a grade; empty when it can be recorded."""
    scores = grade.get("scores", {})
    found = [f"rubric_version is not {rubric['version']}"] if grade.get("rubric_version") != rubric["version"] else []
    found += [f"{name}: no score 0, 1 or 2" for name in rubric["criteria"] if scores.get(name) not in (0, 1, 2)]
    found += [f"{name}: not in the rubric" for name in scores if name not in rubric["criteria"]]
    return found + [f"extra finding without evidence: {f.get('claim')}" for f in grade.get("extra_findings", []) if f.get("confirmed") and not f.get("evidence")]


def record(name: str, grade: dict) -> dict:
    """Stores a grade beside the run; a run keeps its first grade."""
    if found := problems(grade, json.loads(RUBRIC.read_text())):
        raise ValueError("; ".join(found))
    with open(EVAL / name / "grade.json", "x") as out:
        json.dump(grade, out, indent=1)
    return grade


def summary(name: str) -> str:
    """'8/10 +2' = points of the rubric and confirmed extra findings; '-' when nobody graded the run."""
    path = EVAL / name / "grade.json"
    if not path.exists():
        return "-"
    grade = json.loads(path.read_text())
    return f"{sum(grade['scores'].values())}/{2 * len(grade['scores'])} +{sum(bool(f.get('confirmed')) for f in grade.get('extra_findings', []))}"
