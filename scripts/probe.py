"""Run the mainframe capability probes (jcl/probes/*.jcl) and check them against tests/probes/expected.json.

Usage: uv run scripts/probe.py [NAME ...]      default: all probes in expected.json
Exit:  0 all match | 2 mismatch | 3 timeout | 4 unreachable | 5 usage
"""
import argparse
import json
import sys

from mflib import config, jobs, lock

EXPECTED = config.REPO / "tests/probes/expected.json"


def outcome(run) -> dict:
    steps = {s.step: f"ABEND {s.abend}" if s.abend else f"RC={s.rc:04d}" for s in run.result.steps}
    return steps | {s: "NOT RUN" for s in run.result.not_executed}


def check(name: str, want: dict, run) -> list[str]:
    got = outcome(run)
    errors = [f"step {s}: expected {w}, got {got.get(s, 'missing')}" for s, w in want["steps"].items() if got.get(s) != w]
    lines = run.job.text.splitlines()
    errors += [f"no output line starts with {c!r}" for c in want.get("lines", []) if not any(x.startswith(c) for x in lines)]
    errors += [f"unexpected in output: {c!r}" for c in want.get("absent", []) if c in run.job.text]
    errors += [f"runtime error: {e}" for e in run.result.runtime_errors]
    if "report" in want and run.job.report != want["report"]:
        errors.append(f"report differs: {run.job.report!r}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    expected = {k: v for k, v in json.loads(EXPECTED.read_text()).items() if not k.startswith("_")}
    names = a.names or list(expected)
    unknown = [n for n in names if n not in expected]
    if unknown:
        print(f"unknown probes: {unknown}", file=sys.stderr)
        return jobs.USAGE
    failed = 0
    for name in names:
        try:
            run = jobs.submit_and_wait((config.REPO / f"jcl/probes/{name}.jcl").read_text(), 300)
        except (OSError, lock.LockTimeout) as e:
            print(f"mainframe unreachable: {e}", file=sys.stderr)
            return jobs.INFRA
        except jobs.JobTimeout as e:
            print(f"TIMEOUT {name}: {e}")
            return jobs.TIMEOUT
        errors = check(name, expected[name], run)
        failed += bool(errors)
        print(f"{'PASS' if not errors else 'FAIL'}  {name:<8} job={run.job.number}  {run.output}")
        for e in errors:
            print(f"      {e}")
    print(f"{len(names) - failed}/{len(names)} probes match")
    return jobs.FAILED if failed else jobs.OK


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
