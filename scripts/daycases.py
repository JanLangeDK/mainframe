"""Checks the expected results for running a day again, public and private (improvement plan 28; evaluation/blind/roles/restart/).

Usage: uv run scripts/daycases.py control    every obligation and scenario has a case; the reference model agrees; every wrong reading is caught
       uv run scripts/daycases.py private    the same for the private cases; prints counts and numbers only
No model of Anthropic, no MVS, no cost.
Exit: 0 ok | 2 a gap, a difference or a wrong reading that nothing catches
"""
import argparse
import json
import sys

from mflib import dayreference, evaluatorstore, jobs, roles

PUBLIC = roles.HOME / "restart/expected.json"
PRIVATE = evaluatorstore.PRIVATE / "restart-1/holdout.json"


def uncovered(cases: list[dict]) -> list[str]:
    contract = json.loads((roles.HOME / "restart/contract.json").read_text())
    return sorted({o["id"] for o in contract["obligations"]} - {c for case in cases for c in case["covers"]}
                  | {s["id"] for s in contract["scenarios"]} - {s for case in cases for s in case["scenario"].replace(",", " ").split()})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "private"])
    private = ap.parse_args().action == "private"
    cases = json.loads((PRIVATE if private else PUBLIC).read_text())["cases"]
    print(f"{len(cases)} cases, {sum(len(c['steps']) for c in cases)} steps")
    gaps = [] if private else uncovered(cases)
    wrong = {c["id"]: dayreference.differences(c, dayreference.Reference) for c in cases}
    differ = {i: d for i, d in wrong.items() if d}
    print(*(f"no case: {g}" for g in gaps), *(sorted(differ) if private else [d for ds in differ.values() for d in ds]), sep="\n")
    print(f"reference model: agrees with {len(cases) - len(differ)} of {len(cases)}")
    missed = 0
    for reading in dayreference.WRONG:
        caught = [c["id"] for c in cases if c["id"] not in differ and dayreference.differences(c, reading)]
        missed += not caught
        print(f"{'caught' if caught else 'MISSED'} {reading.__name__}: {len(caught)} cases" + ("" if private else f"  {reading.__doc__.split(':')[0]}"))
    return jobs.FAILED if gaps or differ or (missed and not private) else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
