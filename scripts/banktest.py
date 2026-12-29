"""Banking test cases on MVS: tests/banking/<case>/case.json, reports compared with hand-derived expected files.

Usage: uv run scripts/banktest.py [CASE ...]     (default: every case with a case.json)
Each case starts from clean data: bank.py reset, BKINIT, BKLOADM with the case's (or base) masters. Steps:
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
from pathlib import Path

import bank
from mflib import chain, config, golden, jobs

CASES = config.REPO / "tests" / "banking"
OUT = config.RESULTS / "banktest"


def lines(text: str) -> list[str]:
    return [line.rstrip() for line in text.splitlines()]


def compare(case: Path, expected: str, report: str | None) -> list[str]:
    """Differences between the expected file and the report text (empty list = match)."""
    want = lines((case / expected).read_text())
    got = lines(report or "")
    return list(difflib.unified_diff(want, got, expected, "MVS report", lineterm="", n=1))


def run_job(case: Path, step: dict) -> tuple[jobs.Run, list[dict]]:
    values = {"DATE": step.get("date", "")} | step.get("set", {})
    values |= {k: (case / f).read_text().rstrip("\n") for k, f in step.get("files", {}).items()}
    run = jobs.submit_and_wait(chain.job_jcl(step["job"], values), 600)
    print(jobs.describe(run).splitlines()[0])
    return run, [{"job": step["job"], "number": run.job.number, "max_rc": run.result.max_rc,
                  "abends": run.result.abends, "report": chain.report_path(run)}]


def setup(case: Path, spec: dict) -> list[str]:
    masters = case / spec.get("masters", "../base")
    problems = [] if bank.reset() == jobs.OK else ["reset failed"]
    for step in ({"job": "BKINIT"}, {"job": "BKLOADM", "files": {"ACCOUNTS": masters / "accounts.txt",
                                                                 "CUSTOMERS": masters / "customers.txt"}}):
        run, _ = run_job(case, step)
        if jobs.exit_code(run):
            problems.append(f"{step['job']} not OK: {run.output}")
    return problems


def run_step(case: Path, step: dict) -> tuple[int, int, list[dict], dict]:
    """One job or one chain day: (exit code, expected exit, reports {job, number, report} in job order,
    job -> expected file)."""
    want_exit = step.get("exit", jobs.OK)
    if "day" in step:
        text = (case / step["transactions"]).read_text().rstrip("\n") if "transactions" in step else ""
        code, record = chain.run_day(step["day"], text, step.get("restart", False))
        made = [{k: j[k] for k in ("job", "number", "max_rc", "abends", "report")} for j in record["jobs"]]
        return code, want_exit, made, step.get("expect", {})
    run, made = run_job(case, step)
    expects = {step["job"]: step["expect"]} if "expect" in step else {}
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
    result = {"case": case.name, "commit": chain.git_head(), "problems": setup(case, spec), "checks": [],
              "reports": []}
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
    ap.add_argument("cases", nargs="*")
    a = ap.parse_args()
    names = a.cases or sorted(p.parent.name for p in CASES.glob("*/case.json"))
    results = []

    def run_all() -> int:
        for name in names:
            print(f"== case {name}")
            results.append(run_case(CASES / name))
            for p in results[-1]["problems"]:
                print(f"  PROBLEM {p}")
        return jobs.OK

    code = jobs.guarded(run_all)
    if code:
        return code
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    passed = sum(r["ok"] for r in results)
    print(f"{passed}/{len(results)} cases pass  evidence: {out}")
    return jobs.OK if passed == len(results) else jobs.FAILED


if __name__ == "__main__":
    sys.exit(main())
