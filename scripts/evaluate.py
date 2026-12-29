"""Evaluation framework (Phase G): run a task with an orchestration variant in an isolated sandbox, report results.

Usage:
  uv run scripts/evaluate.py run TASK --variant NAME [--model ID] [--base COMMIT] [--keep]
  uv run scripts/evaluate.py validate [TASK...]   # noop must fail, oracle must pass, for every task
  uv run scripts/evaluate.py report               # table of all recorded runs
Method: evaluation/README.md. Evidence: results/eval/<run>/run.json.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mflib import evaluate  # noqa: E402


def show(run_dir: Path) -> dict:
    r = json.loads((run_dir / "run.json").read_text())
    if "error" in r:
        print(f"{r['run_id']}: ERROR {r['error']}")
        return r
    checks = " ".join(f"{c['name']}={'ok' if c['passed'] else 'FAIL'}" for c in r["checks"])
    teardown = f" teardown rc={r['teardown']['rc']}" if "teardown" in r else ""
    print(f"{r['run_id']}: functional={'PASS' if r['functional_pass'] else 'FAIL'} {checks} "
          f"agent {r['agent']['seconds']}s files {len(r['files_changed'])}{teardown}")
    return r


def validate(task_ids: list[str]) -> int:
    bad = 0
    for t in task_ids or sorted(p.name.split("-")[0] for p in evaluate.TASKS.iterdir() if p.is_dir()):
        for variant, expect in (("noop", False), ("oracle", True)):
            r = show(evaluate.run(t, variant, model="none"))
            if "error" in r or r["functional_pass"] != expect or r["regressions"] or r.get("teardown", {}).get("rc", 0):
                print(f"  VALIDATION FAILED: {t} {variant} expected functional={expect}, regressions none")
                bad += 1
    print("checks discriminate on every task" if not bad else f"{bad} validation failures")
    return 2 if bad else 0


def report() -> int:
    rows = [json.loads(p.read_text()) for p in sorted(evaluate.OUT.glob("*/run.json"))]
    print("| Run | Task | Variant | Model used | Functional | Regressions | Agent s | Checks s | Turns | Subagents "
          "| Est. cost USD | Files |")
    print("|" + "---|" * 12)
    for r in rows:
        if "error" in r or "agent" not in r:
            print(f"| {r['run_id']} | {r['task']['id']} | {r['variant']} | | ERROR: {r.get('error', 'old format')} |")
            continue
        a = r["agent"]
        models = a.get("models", r["model_requested"])
        print(f"| {r['run_id']} | {r['task']['id']} v{r['task']['version']} | {r['variant']} | {models} | "
              f"{r['functional_pass']} | {len(r['regressions'])} | {a['seconds']} | {r['check_seconds']} | "
              f"{a.get('num_turns', 'n/a')} | {a.get('subagent_calls', 'n/a')} | {a.get('estimated_cost_usd', 'n/a')} | "
              f"{len(r['files_changed'])} |")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("task")
    r.add_argument("--variant", required=True)
    r.add_argument("--model", default="none")
    r.add_argument("--base", default="HEAD")
    r.add_argument("--keep", action="store_true")
    v = sub.add_parser("validate")
    v.add_argument("tasks", nargs="*")
    sub.add_parser("report")
    a = ap.parse_args()
    if a.action == "run":
        show(evaluate.run(a.task, a.variant, a.model, a.base, a.keep))
        return 0
    return validate(a.tasks) if a.action == "validate" else report()


if __name__ == "__main__":
    sys.exit(main())
