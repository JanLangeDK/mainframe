"""Banking batch jobs, Python semantic modernization. Contract: modernization/banking/CONTRACT.md.

Usage: bank.py JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
"""
import argparse
import sys
from pathlib import Path

from jobs import JOBS
from store import Store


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
    res = JOBS[a.job](Store(Path(a.data)), a.date, pairs(a.set), pairs(a.file))
    for line in res.log:
        print(line, file=sys.stderr)
    for code in res.abends:
        print(f"ABEND {code}", file=sys.stderr)
    for step in res.not_executed:
        print(f"NOT EXECUTED {step}", file=sys.stderr)
    if res.lines:
        sys.stdout.write("\n".join(res.lines) + "\n")
    return res.rc


if __name__ == "__main__":
    sys.exit(main())
