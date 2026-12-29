"""Banking batch jobs, Python direct translation. Contract: modernization/banking/CONTRACT.md.

Usage: bank.py JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
"""
import argparse
import sys
from pathlib import Path

from jobs import JOBS
from system import Catalog, Job


def pairs(items: list[str]) -> dict[str, str]:
    return dict(x.split("=", 1) for x in items)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", choices=sorted(JOBS))
    ap.add_argument("--data", required=True)
    ap.add_argument("--date", default="")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--file", action="append", default=[])
    a = ap.parse_args()
    files = {k: Path(v).read_text().splitlines() if Path(v).exists() else []
             for k, v in pairs(a.file).items()}
    job = Job(Catalog(Path(a.data)), a.job).run(JOBS[a.job](a.date, pairs(a.set), files))
    for line in job.log:
        print(line, file=sys.stderr)
    for code in job.abends:
        print(f"ABEND {code}", file=sys.stderr)
    for step in job.not_executed:
        print(f"NOT EXECUTED {step}", file=sys.stderr)
    if job.report:
        sys.stdout.write("\n".join(job.report) + "\n")
    return job.max_rc


if __name__ == "__main__":
    sys.exit(main())
