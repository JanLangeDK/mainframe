"""Regression suite: compile + run each case on MVS and compare the report with expected.txt.

Layout: tests/cases/<suite>/case.json + tests/cases/<suite>/<case>/{input.dat,expected.txt}
Usage:  uv run scripts/regress.py [SUITE ...] [--case NAME] [--timeout SECS]
Exit:   0 all pass | 2 any failure | 3 timeout | 4 mainframe unreachable | 5 usage
"""
import argparse
import json
import sys
import time
from pathlib import Path

from mflib import cobol, config, jobs, lock, report

CASES = config.REPO / "tests/cases"


def run_case(suite: dict, case: Path, timeout: float) -> dict:
    src = (config.REPO / suite["source"]).read_text()
    inputs = {dd: (case / f).read_text() for dd, f in suite["inputs"].items()}
    name = f"R{case.name.upper()}"[:8]
    jcl = cobol.build_jcl(name, src, cobol.load_copybooks(src, config.REPO / "copybooks"),
                          inputs=inputs, outputs=suite["outputs"])
    try:
        run = jobs.submit_and_wait(jcl, timeout)
    except jobs.JobTimeout as e:
        return {"case": case.name, "status": "TIMEOUT", "error": str(e)}
    actual = report.lines(run.job.report or "")
    expected = report.lines((case / "expected.txt").read_text())
    d = report.diff(expected, actual)
    new_warnings = run.result.unexpected_diagnostics(suite.get("allowed_warnings", []))
    ok = run.result.ok() and run.job.report is not None and not d and not new_warnings
    return {"case": case.name, "status": "PASS" if ok else "FAIL", "job": run.job.number,
            "steps": [(s.step, s.proc, s.rc, s.abend) for s in run.result.steps],
            "runtime_errors": run.result.runtime_errors, "new_warnings": new_warnings, "diff": d, "evidence": str(run.output),
            "report": str(run.output.with_suffix(".report.txt"))}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("suites", nargs="*")
    ap.add_argument("--case")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args()
    suites = a.suites or sorted(p.parent.name for p in CASES.glob("*/case.json"))
    results = []
    try:
        for s in suites:
            suite = json.loads((CASES / s / "case.json").read_text())
            for case in sorted(p for p in (CASES / s).iterdir() if p.is_dir() and (not a.case or p.name == a.case)):
                r = run_case(suite, case, a.timeout) | {"suite": s}
                results.append(r)
                print(f"{r['status']:<7} {s}/{r['case']}  job={r.get('job')}  {r.get('evidence', r.get('error', ''))}")
                for w in r.get("new_warnings", []):
                    print(f"        unexpected compiler diagnostic {w}")
                for line in r.get("diff", []):
                    print(f"        {line}")
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    except (OSError, lock.LockTimeout) as e:
        print(f"mainframe unreachable: {e}", file=sys.stderr)
        return jobs.INFRA
    out = config.RESULTS / "regression" / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"{passed}/{len(results)} passed  summary: {out}")
    if any(r["status"] == "TIMEOUT" for r in results):
        return jobs.TIMEOUT
    return jobs.OK if results and passed == len(results) else jobs.FAILED


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
