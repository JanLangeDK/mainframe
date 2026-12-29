"""Compare the modern implementations from their latest local banktest evidence (Phase F).

Usage: uv run scripts/modcompare.py [--json]
Run `uv run scripts/banktest.py --impl NAME` (all cases, committed code) first: only evidence without the '-dirty'
mark is used. Timings are per job process (start-up included). Exit 2 if any implementation lacks a full passing run.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mflib import modern  # noqa: E402

COLUMNS = [("name", "Implementation"), ("strategy", "Strategy"), ("files", "Files"), ("lines", "Lines"),
           ("passed", "Cases"), ("golden", "Golden"), ("jobs", "Jobs"), ("elapsed", "Elapsed s"), ("cpu", "CPU s"),
           ("volume_elapsed", "Volume s")]


def main() -> int:
    rows = [modern.summary(n) for n in modern.registry()]
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
        return 0
    print("| " + " | ".join(h for _, h in COLUMNS) + " |")
    print("|" + "---|" * len(COLUMNS))
    for r in rows:
        print("| " + " | ".join(str(r[k]) for k, _ in COLUMNS) + " |")
    incomplete = any(r["cases"] == 0 or r["passed"] < r["cases"] or r["golden"] < r["cases"] for r in rows)
    return 2 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
