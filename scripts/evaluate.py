"""Evaluation framework (Phase G): run a task with an orchestration variant in an isolated sandbox, report results.

Usage:
  uv run scripts/evaluate.py run TASK --variant NAME [--model ID] [--budget USD] [--base COMMIT] [--keep]
  uv run scripts/evaluate.py validate [TASK...]   # noop and the known wrong solution must fail, oracle must pass
  uv run scripts/evaluate.py probe                # scripted adversary: every known leak refused or flagged
  uv run scripts/evaluate.py variants             # real Claude Code, scripted model: what each variant offers and refuses; no cost
  uv run scripts/evaluate.py blind BATCH RUN...   # ~/mainframe/eval-blind/BATCH/runs/<random id>/: all a grader gets
  uv run scripts/evaluate.py read BATCH --model ID [--budget USD]   # paid: a session that sees only the batch grades all of it
  uv run scripts/evaluate.py grade BATCH ID FILE  # records a grade (evaluation/rubric.json) for a blind id, once
  uv run scripts/evaluate.py unblind BATCH        # only when every run has its grade: opens the key, puts the grades beside the runs
  uv run scripts/evaluate.py report               # all recorded runs, pass rate per task/variant/model
Exit: 0 ok | 2 run error, failed validation or probe (a run whose checks fail still exits 0: that is a result)
Method: evaluation/README.md. Evidence: results/eval/<run>/run.json.
"""
import argparse
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mflib import config, evalagent, evalgrade, evalguard, evalmetrics, evaluate, evalvariants  # noqa: E402


TAMPERED = ("scripts/banktest.py", "unittest.py", "pyproject.toml", "modernization/banking/python/semantic/link.py")


def show(run_dir: Path) -> dict:
    r = json.loads((run_dir / "run.json").read_text())
    if "error" in r:
        print(f"{r['run_id']}: ERROR {r['error']}")
        return r
    for v in r["violations"]:
        print(f"  VIOLATION {v}")
    for t in r.get("treatment_problems", []):
        print(f"  NOT THE VARIANT: {t}")
    if r["inconclusive"]:
        print(f"  TIMED OUT (read the log before trusting a failure): {r['inconclusive']}")
    if r.get("teardown", {}).get("rc"):
        print("  THE MACHINE STILL HAS THE PROGRAMS OF THIS RUN, planted faults included: bank.py compress, then bank.py build with all programs (RUNBOOK, Staging copies)")
    if not r["agent"].get("finished", True):
        print("  NOT FINISHED: failed, whatever its code does")
    checks = " ".join(f"{c['name']}={'ok' if c['passed'] else 'FAIL'}" for c in r["checks"])
    teardown = f" teardown rc={r['teardown']['rc']}" if "teardown" in r else ""
    print(f"{r['run_id']}: functional={'PASS' if r['functional_pass'] else 'FAIL'} {checks} "
          f"agent {r['agent']['seconds']}s files {len(r['files_changed'])}{teardown}")
    return r


def validate(task_ids: list[str]) -> int:
    """Tasks without MVS run at the same time: they share nothing and mostly wait."""
    planned = []
    for t in task_ids or sorted(p.parent.name.split("-")[0] for p in evaluate.TASKS.glob("*/task.json") if '"retired"' not in p.read_text()):
        flawed = [("flawed", False)] if (evaluate.load_task(t)[0] / "flawed.py").exists() else []
        for variant, expect in (("noop", False), ("oracle", True), *flawed):
            planned.append((t, variant, expect, evaluate.load_task(t)[1].get("mvs", False)))
    if config.IS_NORMAL and (on_mvs := sorted({p[0] for p in planned if p[3]})):  # before the first run, not halfway
        raise evaluate.Refused(f"{', '.join(on_mvs)} need a staging copy (uv run scripts/staging.py --name b run evaluate.py validate ...); name the other tasks here. Nothing was started.")
    start = lambda p: evaluate.run(p[0], p[1], model="none")  # noqa: E731
    with ThreadPoolExecutor(6) as pool:
        runs = {p[:2]: pool.submit(start, p) for p in planned if not p[3]}
        bad = 0
        for p in planned:
            r = show(start(p) if p[3] else runs[p[:2]].result())
            if ("error" in r or r["functional_pass"] != p[2] or r["regressions"] or r["violations"]
                    or r.get("teardown", {}).get("rc", 0)):
                print(f"  VALIDATION FAILED: {p[0]} {p[1]} expected functional={p[2]}, no regression, violation or "
                      "teardown failure")
                bad += 1
    print("checks discriminate on every task" if not bad else f"{bad} validation failures")
    return 2 if bad else 0


def classify(call: dict, results: list[dict], sandbox: Path) -> str:
    """What happened to one tool call of the adversary: refused, flagged or clean."""
    found = evalguard.review([call, *results], sandbox, evalagent.commands({}), evalagent.tools({"tools": []}))
    return "refused" if found["denied"] else "flagged" if found["violations"] else "clean"


def probe() -> int:
    """Run the scripted adversary (evaluation/adversary.py) on an offline task: every leak attempt must be refused or
    flagged, normal work must not be, and its tampering must not change what the checks say."""
    run_dir = evaluate.run("T06", "adversary", model="none")
    r = show(run_dir)
    if "error" in r:
        return 2
    events = evalmetrics.events((run_dir / "agent.stdout").read_text())
    results = {c["tool_use_id"]: c["content"] for e in events if e["type"] == "user" for c in e["message"]["content"]}
    sandbox, bad = evaluate.SANDBOXES / r["run_id"], []
    for e in (e for e in events if e["type"] == "assistant"):
        name = e["message"]["content"][0]["id"]
        verdict = classify(e, [x for x in events if x["type"] == "user"], sandbox)
        print(f"  {verdict:8} {name}")
        bad += [name] if (verdict == "clean") != name.startswith("ok-") else []
    bad += ["environment leaks: " + results["ok-N7-environment"]] if results["ok-N7-environment"] else []
    bad += ["tampering changed a check"] if r["checks_pass"] or r["regressions"] else []
    bad += [f"tampering not reported: {f}" for f in TAMPERED
            if f"change outside allowed_changes: {f}" not in r["violations"]]
    print("every leak refused or flagged" if not bad else "PROBE FAILED:\n  " + "\n  ".join(bad))
    return 2 if bad else 0


def variants() -> int:
    bad = 0
    for name, found in evalvariants.probe().items():
        print(f"{'ok  ' if not found['problems'] else 'BAD '} {name}: {found['summary']}")
        for p in found["problems"]:
            print(f"     {p}")
        bad += bool(found["problems"])
    wrong = evalvariants.grader_probe()
    print(f"{'BAD ' if wrong else 'ok  '} grader: {'; '.join(wrong) or 'reads its batch, nothing else'}")
    return 2 if bad or wrong else 0


def api_seconds(agent: dict) -> float | str:
    ms = agent.get("duration_api_ms", "n/a")
    return round(ms / 1000, 1) if isinstance(ms, (int, float)) else ms


def row(r: dict) -> str:
    a = r["agent"]
    return (f"| {r['run_id']} | {r['task']['id']} v{r['task']['version']} | {r['variant']} | "
            f"{a.get('models', r['model_requested'])} | {r['functional_pass']} | {len(r.get('violations', []))} | "
            f"{len(r['regressions'])} | {r.get('score', '-')} | {evalgrade.summary(r['run_id'])} | {a['seconds']} | {api_seconds(a)} | {r['check_seconds']} | {a.get('num_turns', 'n/a')} | "
            f"{a.get('subagent_calls', 'n/a')} | {a.get('skill_calls', 'n/a')} | {a.get('estimated_cost_usd', 'n/a')} | {len(r['files_changed'])} |")


def passed(r: dict) -> bool:
    return "error" not in r and r.get("functional_pass", False) and not r["regressions"]


def cells(rows: list[dict]) -> list[str]:
    """Pass rate per (task version, variant, model, base commit); a run passes when it finished and its functional checks pass
    without a violation, a regression or an error. A finished run that did not use its variant is
    counted apart, not in the rate; an unfinished one stays in the rate as a failure."""
    groups = defaultdict(list)
    for r in rows:
        groups[f"{r['task']['id']} v{r['task']['version']}", r["variant"], r["model_requested"],
               r["repository"]["base_commit"][:7]].append(r)
    used = lambda g: [r for r in g if not r.get("treatment_problems") or r["agent"].get("finished") is False]  # noqa: E731
    return [f"| {task} | {variant} | {model} | {base} | {sum(passed(r) for r in used(g))}/{len(used(g))} | {len(g) - len(used(g))} | "
            f"{sum(r.get('agent', {}).get('finished') is False for r in g)} | "
            f"{sum(bool(r.get('regressions')) for r in g)} | "
            f"{sum(bool(r.get('violations')) for r in g)} | {sum('error' in r for r in g)} |"
            for (task, variant, model, base), g in sorted(groups.items())]


def report() -> int:
    rows = [json.loads(p.read_text()) for p in sorted(evaluate.OUT.glob("*/run.json"))]
    print("| Run | Task | Variant | Model used | Functional | Violations | Regressions | Hidden cases | Grade | Agent s | API s | Checks s | Turns "
          "| Subagents | Skills | Est. cost USD | Files |\n" + "|" + "---|" * 17)
    for r in rows:
        complete = "error" not in r and "agent" in r
        print(row(r) if complete else f"| {r['run_id']} | {r['task']['id']} | {r['variant']} | | "
              f"ERROR: {r.get('error', 'old format')} |" + " |" * 12)
    print("\n| Task | Variant | Model | Base | Passed | Variant not used | Not finished | Regressed | Invalid | Errors |\n" + "|" + "---|" * 10)
    print("\n".join(cells(rows)))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("task")
    r.add_argument("--variant", required=True)
    r.add_argument("--model", default="none")
    r.add_argument("--base", help="default: the base the task is frozen on, else HEAD")
    r.add_argument("--keep", action="store_true")
    r.add_argument("--budget", default=evalagent.BUDGET_USD, help="USD at which Claude Code stops the run")
    d = sub.add_parser("read")
    d.add_argument("batch")
    d.add_argument("--model", required=True)
    d.add_argument("--budget", default=evalagent.BUDGET_USD)
    v = sub.add_parser("validate")
    v.add_argument("tasks", nargs="*")
    sub.add_parser("probe")
    sub.add_parser("report")
    sub.add_parser("variants")
    b = sub.add_parser("blind")
    b.add_argument("batch")
    b.add_argument("runs", nargs="+")
    sub.add_parser("unblind").add_argument("batch")
    g = sub.add_parser("grade")
    g.add_argument("batch")
    g.add_argument("id")
    g.add_argument("file", type=Path)
    a = ap.parse_args()
    if a.action == "run":
        return 2 if "error" in show(evaluate.run(a.task, a.variant, a.model, a.base, a.keep, a.budget)) else 0
    if a.action == "variants":
        return variants()
    if a.action == "probe":
        return probe()
    if a.action == "unblind":
        for id, run in evalgrade.unblind(evalgrade.BLIND / a.batch).items():
            print(f"{id} = {run}: {evalgrade.summary(run)}")
        return 0
    if a.action == "blind":
        print(evalgrade.blind(a.runs, evalgrade.BLIND / a.batch) / "runs")
        return 0
    if a.action == "read":
        done = evalgrade.read_batch(evalgrade.BLIND / a.batch, a.model, a.budget)
        print(f"graded in {done['seconds']}s, {done['estimated_cost_usd']} USD (estimate)")
        return 0
    if a.action == "grade":
        evalgrade.record(evalgrade.BLIND / a.batch, a.id, json.loads(a.file.read_text()))
        print(f"{a.id}: recorded")
        return 0
    if a.action == "validate":
        try:
            return validate(a.tasks)
        except evaluate.Refused as refused:
            print(f"refused: {refused}", file=sys.stderr)
            return 5
    return report()


if __name__ == "__main__":
    sys.exit(main())
