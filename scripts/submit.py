"""Submit a JCL deck to MVS through the ASCII card reader and collect verified results.

Usage: uv run scripts/submit.py JCLFILE [--timeout SECS] [--max-rc N]
Exit:  0 ok | 1 RC above max | 2 abend/JCL error/step skipped/runtime error | 3 timeout | 4 mainframe unreachable | 5 usage
"""
import argparse
import sys
from pathlib import Path

from mflib import jobs, lock


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jcl", type=Path)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--max-rc", type=int, default=4)
    a = ap.parse_args()
    try:
        jcl = a.jcl.read_text()
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    return jobs.run_and_report(jcl, a.timeout, a.max_rc)


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
