"""Golden masters for the banking test cases (Phase D). See scripts/mflib/golden.py.

Usage:
  uv run scripts/golden.py capture results/banktest/RUN.json [CASE ...]   verified clean run -> candidates
  uv run scripts/golden.py accept CASE --review docs/qa/REVIEW.md          reviewed candidate -> tests/golden
  uv run scripts/golden.py status                                          golden masters and candidates
Exit 0 ok, 5 refused (unverified or dirty run, missing or unmatched review, golden master exists).
"""
import argparse
import json
import sys
from pathlib import Path

from mflib import golden, jobs


def capture(run: Path, cases: list[str]) -> int:
    results = [r for r in json.loads(run.read_text()) if not cases or r["case"] in cases]
    unknown = set(cases) - {r["case"] for r in results}
    if unknown:
        raise golden.Refused(f"cases not in {run}: {sorted(unknown)}")
    for r in results:
        target = golden.capture(r, str(run))
        print(f"{r['case']}: {len(r['reports'])} reports -> {target}  digest {golden.digest(target / 'manifest.json')}")
    return jobs.OK


def status() -> int:
    for kind, root in (("golden", golden.GOLDEN), ("candidate", golden.CANDIDATES)):
        for m in sorted(root.glob("*/manifest.json")):
            d = json.loads(m.read_text())
            print(f"{kind:9} {d['case']:16} {len(d['files']):3} reports  commit {d['commit'][:7]}  digest {golden.digest(m)}")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    c = sub.add_parser("capture")
    c.add_argument("run", type=Path)
    c.add_argument("cases", nargs="*")
    a = sub.add_parser("accept")
    a.add_argument("case")
    a.add_argument("--review", type=Path, required=True)
    sub.add_parser("status")
    args = ap.parse_args()
    try:
        if args.action == "capture":
            return capture(args.run, args.cases)
        if args.action == "accept":
            print(f"accepted -> {golden.accept(args.case, args.review)}")
            return jobs.OK
        return status()
    except golden.Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return jobs.USAGE


if __name__ == "__main__":
    sys.exit(main())
