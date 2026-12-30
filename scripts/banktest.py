"""Banking test cases on MVS: tests/banking/<case>/case.json, reports compared with hand-derived expected files.

Usage: uv run scripts/banktest.py [--impl NAME] [CASE ...]     (default: every case with a case.json)
--impl runs a modern implementation locally instead of MVS (modernization/banking/implementations.json,
contract in modernization/banking/CONTRACT.md); same cases, expected files and golden masters.
Each case starts from clean data: bank.py reset, BKINIT, BKLOADM with the case's (or base) masters, unless the
case says "continue": true (MVS only: the steps run against the current data, e.g. to verify a recovery). Steps:
  {"job": "BKVAL", "date": "...", "set": {...}, "files": {"K": "file"}, "expect": "file"}   one job
  {"day": "YYYYMMDD", "transactions": "file", "restart": false, "exit": 0, "expect": {"BKINT": "file"}}  chain
Comparison: exact, trailing blanks ignored (the printer trims them). Every report produced is also compared
with the case's golden master in tests/golden/ when one exists (scripts/golden.py). Exit 0 all match, 2 any
difference or unexpected result; evidence in results/banktest/.
"""
import argparse
import difflib
import json
import sys
import time
from contextlib import nullcontext
from pathlib import Path

import bank
from mflib import chain, config, golden, jobs, lock, modern

CASES = config.REPO / "tests" / "banking"
OUT = config.RESULTS / "banktest"


def lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.splitlines()]


def compare(case: Path, expected: str, report: str | None) -> list[str]:
    """Differences between the expected file and the report text (empty list = match)."""
    want = lines((case / expected).read_text())
    got = lines(report or "")
    return list(difflib.unified_diff(want, got, expected, "MVS report", lineterm="", n=1))


def setup_steps(case: Path, spec: dict) -> list[dict]:
    """BKINIT, then BKLOADM with the case's (or base) masters."""
    masters = case / spec.get("masters", "../base")
    return [{"job": "BKINIT"},
            {"job": "BKLOADM", "files": {"ACCOUNTS": masters / "accounts.txt", "CUSTOMERS": masters / "customers.txt"}}]


def expected_reports(step: dict) -> dict:
    """Job -> expected file of one step."""
    if "day" in step:
        return step.get("expect", {})
    return {step["job"]: step["expect"]} if "expect" in step else {}


class Local:
    """Backend for a modern implementation: a fresh data directory per case, same step semantics as MVS."""

    def __init__(self, impl: str, out: Path):
        self.impl, self.out, self.runner = impl, out, None

    def setup(self, case: Path, spec: dict) -> list[str]:
        self.runner = modern.Runner(self.impl, self.out / case.name / "data", self.out / case.name)
        problems = []
        for step in setup_steps(case, spec):
            o = self.runner.job(step["job"], files=step.get("files"))
            if o.exit_code():
                problems.append(f"{step['job']} not OK: {o.diagnostics}")
        return problems

    def step(self, case: Path, step: dict) -> tuple[int, list[dict]]:
        if "day" in step:
            tran = case / step["transactions"] if "transactions" in step else None
            code, done = self.runner.day(step["day"], tran, step.get("restart", False))
            return code, [o.entry() for o in done]
        o = self.runner.job(step["job"], step.get("date", ""), step.get("set"),
                            {k: case / f for k, f in step.get("files", {}).items()})
        return o.exit_code(), [o.entry()]


LOCAL: Local | None = None
CONFIRM = False  # --confirm: the test data of the normal MVS may be deleted


def run_job(case: Path, step: dict) -> tuple[jobs.Run, list[dict]]:
    values = {"DATE": step.get("date", "")} | step.get("set", {})
    values |= {k: (case / f).read_text().rstrip("\n") for k, f in step.get("files", {}).items()}
    run = jobs.submit_and_wait(chain.job_jcl(step["job"], values), 600)
    print(jobs.describe(run).splitlines()[0])
    return run, [{"job": step["job"], "number": run.job.number, "max_rc": run.result.max_rc,
                  "abends": run.result.abends, "report": chain.report_path(run)}]


def setup(case: Path, spec: dict) -> list[str]:
    if LOCAL:
        return LOCAL.setup(case, spec)
    problems = [] if bank.reset(confirm=CONFIRM) == jobs.OK else ["reset failed"]
    for step in setup_steps(case, spec):
        run, _ = run_job(case, step)
        if jobs.exit_code(run):
            problems.append(f"{step['job']} not OK: {run.output}")
    return problems


def run_step(case: Path, step: dict) -> tuple[int, int, list[dict], dict]:
    """One job or one chain day: (exit code, expected exit, reports {job, number, report} in job order,
    job -> expected file)."""
    want_exit = step.get("exit", jobs.OK)
    expects = expected_reports(step)
    if LOCAL:
        code, made = LOCAL.step(case, step)
        return code, want_exit, made, expects
    if "day" in step:
        text = (case / step["transactions"]).read_text().rstrip("\n") if "transactions" in step else ""
        code, record = chain.run_day(step["day"], text, step.get("restart", False))
        made = [{k: j[k] for k in ("job", "number", "max_rc", "abends", "report")} for j in record["jobs"]]
        return code, want_exit, made, expects
    run, made = run_job(case, step)
    return jobs.exit_code(run), want_exit, made, expects


def check(case: Path, expected: str, report: str | None) -> dict:
    """Compare one report with its expected file and print the outcome."""
    diff = compare(case, expected, Path(report).read_text() if report else None)
    print(f"  {'MATCH' if not diff else 'DIFF '} {case.name}/{expected}")
    for d in diff[:40]:
        print("    " + d)
    return {"expected": expected, "report": report, "match": not diff}


def check_golden(case: str, result: dict) -> list[str]:
    """Compare the produced reports with the case's golden master, if any; record and print the outcome."""
    if result["problems"]:
        result["golden"] = "skipped"
        return []
    diffs = golden.compare(case, result["reports"])
    if diffs is None:
        result["golden"] = "none"
    elif diffs:
        result["golden"] = diffs
    else:
        result["golden"] = "match"
    print(f"  GOLDEN {'DIFF' if diffs else result['golden']}")
    for d in diffs or []:
        print(f"    {d}")
    return diffs or []


def run_case(case: Path) -> dict:
    spec = json.loads((case / "case.json").read_text())
    result = {"case": case.name, "commit": chain.git_head(), "impl": LOCAL.impl if LOCAL else "mvs",
              "problems": [] if spec.get("continue") else setup(case, spec), "checks": [], "reports": []}
    steps = [] if result["problems"] else spec["steps"]
    for step in steps:
        code, want_exit, made, expects = run_step(case, step)
        result["reports"] += made
        reports = {r["job"]: r["report"] for r in made}
        if code != want_exit:
            result["problems"].append(f"{step.get('day') or step['job']}: exit {code}, expected {want_exit}")
        result["checks"] += [check(case, expected, reports.get(job)) for job, expected in expects.items()]
        if result["problems"]:
            break
    diffs = check_golden(case.name, result)
    result["ok"] = not result["problems"] and not diffs and all(c["match"] for c in result["checks"])
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*", type=config.sandbox_path)
    ap.add_argument("--impl", help="modern implementation name (local run, no MVS)")
    ap.add_argument("--confirm", action="store_true", help="allow the test on the normal MVS (deletes HERC02.BANK.* data)")
    a = ap.parse_args()
    global LOCAL, CONFIRM
    CONFIRM = a.confirm
    if not a.impl and not bank.may_reset(bank.PREFIX, CONFIRM):
        return jobs.USAGE
    out_dir = OUT
    if a.impl:
        out_dir = OUT / a.impl / time.strftime("%Y%m%d-%H%M%S")
        modern.build(a.impl)
        LOCAL = Local(a.impl, out_dir)
    names = a.cases or sorted(p.parent.name for p in CASES.glob("*/case.json"))
    results = []

    def run_all() -> int:
        for name in names:
            print(f"== case {name}")
            results.append(run_case(CASES / name))
            for p in results[-1]["problems"]:
                print(f"  PROBLEM {p}")
        return jobs.OK

    code = run_all() if LOCAL else jobs.guarded(run_all)
    if code:
        return code
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / ("results.json" if LOCAL else f"{time.strftime('%Y%m%d-%H%M%S')}.json")
    out.write_text(json.dumps(results, indent=2) + "\n")
    passed = sum(r["ok"] for r in results)
    print(f"{passed}/{len(results)} cases pass  evidence: {out}")
    return jobs.OK if passed == len(results) else jobs.FAILED


if __name__ == "__main__":
    with nullcontext() if "--impl" in sys.argv else lock.experiment_guard():
        sys.exit(main())
