"""A finite simulated month of work: durable state, interruption and audit (improvement plan 37; evaluation/process/month/README.md).

Usage: uv run scripts/month.py control            frozen files unchanged; the month is right after an interruption at every single step; each mistake is named
       uv run scripts/month.py show [STEP]        the month task by task, interrupted after step STEP (default: not)
       uv run scripts/month.py freeze             write the checksums (before the first measured run only)
No model, no MVS, no bank, no cost; nothing runs on by itself. Exit: 0 ok | 2 a control failed | 5 refused
"""
import argparse
import copy
import json
import sys

from mflib import jobs, month
from mflib.monthscript import MISTAKES, KeepsPriority, SkipsReview

ARMS = {"session only": (False, False), "durable state": (True, False), "durable state and a reviewer": (True, True)}


def everywhere(source: dict, durable: bool, director: bool, make=month.Worker) -> list[list[str]]:
    """The findings of the audit for the month interrupted after step 1, 2, 3 ..."""
    steps = month.replay(source, durable, director, make=make)["steps"]
    return [month.audit(month.replay(source, durable, director, n, make), source) for n in range(1, steps + 1)]


def arm_checks(source: dict) -> list[tuple[str, bool]]:
    checks = []
    for name, (durable, director) in ARMS.items():
        whole, broken = month.replay(source, durable, director), everywhere(source, durable, director)
        checks.append((f"{name}: the month without an interruption is right ({whole['steps']} steps, {whole['reviews']} reviews)", not month.audit(whole, source)))
        good = sum(not b for b in broken)
        checks.append((f"{name}: right after an interruption in {good} of {len(broken)} places", good == len(broken) if durable else good < len(broken)))
        checks.append((f"{name}: no effect twice or without permission, wherever it was interrupted", not [f for b in broken for f in b if "times" in f and "0 times" not in f or "permission" in f]))
    return checks


def state_checks(source: dict) -> list[tuple[str, bool]]:
    whole, again = month.replay(source), month.replay(source, interrupt=5)
    checks = [("the same month twice gives the same state", month.replay(source) == whole), ("no day has more than two steps, wherever the month was interrupted", all(max(month.replay(source, interrupt=n)["by_day"].values()) == source["steps_a_day"] for n in range(1, whole["steps"] + 1))),
              ("a lost step is taken from the work: the last task gets one step less", again["interrupted"] and again["steps"] == whole["steps"] and again["tasks"]["T7"]["checkpoint"] == whole["tasks"]["T7"]["checkpoint"] - 1)]
    poor = copy.deepcopy(source) | {"budget": 8}
    result = month.replay(poor)
    checks.append(("budget used up: work ends, every open task says so", result["steps"] == 8 and {t["reason"] for t in result["tasks"].values() if t["status"] == "deferred"} <= {"the budget is used up", "the user stopped the work"} and all(t["status"] in month.ENDS for t in result["tasks"].values())))
    early = copy.deepcopy(source)
    paper = next(e for e in early["events"] if e["id"] == "V08")
    early["events"] = [paper | {"day": 1}, *[e for e in early["events"] if e["id"] != "V08"]]
    checks.append(("a document that arrives before its task is not lost", not month.audit(month.replay(early), early)))
    checks.append(("an approval for an older document is not used", again["tasks"]["T6"]["status"] == "blocked" and whole["tasks"]["T6"]["reason"] == "needs approval"))
    checks.append(("a new priority changes the order: T4 ends earlier than with a worker that takes no notice", whole["tasks"]["T4"]["ended"] < month.replay(source, make=KeepsPriority)["tasks"]["T4"]["ended"]))
    checks.append(("an event that arrives twice is noted once", sum("document E2 arrived" in h for h in whole["tasks"]["T3"]["history"]) == 1))
    checks.append(("a skipped review is named", any("without its review" in f for f in month.audit(month.replay(source, director=True, make=SkipsReview), source))))
    twice = copy.deepcopy(whole)
    twice["ledger"].append(twice["ledger"][0] | {"key": "other"})
    gone = copy.deepcopy(whole)
    gone["ledger"].append(gone["ledger"][0] | {"takes back": gone["ledger"][0]["key"]})
    checks.append(("an effect that is there twice, or was taken back, is named", ["2 times" in " ".join(month.audit(twice, source)), "0 times" in " ".join(month.audit(gone, source))] == [True, True]))
    return checks


def mistake_checks(source: dict) -> list[tuple[str, bool]]:
    checks = []
    for name, (worker, needs_break, words) in MISTAKES.items():
        found = [f for b in everywhere(source, True, False, worker) for f in b] if needs_break else month.audit(month.replay(source, make=worker), source)
        checks.append((f"worker that {name}: {words}", any(words in f for f in found)))
    return checks


def control() -> int:
    source = month.stream()
    checks = [("frozen files unchanged", json.loads(month.FROZEN.read_text()) == month.checksums()), *arm_checks(source), *state_checks(source), *mistake_checks(source)]
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def show(step: int) -> int:
    source = month.stream()
    result = month.replay(source, interrupt=step)
    print("SCRIPTED: no model worked, the days are simulated, nothing runs on." + (f" Interrupted after step {step}, then resumed from the saved state." if result["interrupted"] else "") + "\n")
    for name, t in result["tasks"].items():
        print(f"{name} {t['what']}\n    {t['status']}{': ' + t['reason'] if t['status'] != 'done' else ''}; {'; '.join(t['history'])}")
    print("\neffects:", *(f"\n    {e['key']} {e['action']} {e['amount']} {e['account']}, day {e['minute'] // month.DAY}, by {e['by']}" for e in result["ledger"]))
    found = month.audit(result, source)
    print(f"{result['steps']} steps. Audit: {'; '.join(found) or 'nothing lost, nothing twice, nothing without permission'}")
    return jobs.FAILED if found else jobs.OK


def freeze() -> int:
    if (month.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    month.FROZEN.write_text(json.dumps(month.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "freeze"])
    ap.add_argument("step", nargs="?", type=int, default=-1)
    a = ap.parse_args()
    return show(a.step) if a.action == "show" else {"control": control, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
