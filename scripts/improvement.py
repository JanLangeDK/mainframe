"""One controlled improvement of a way of working (improvement plan 40; evaluation/process/improvement/README.md).

Usage: uv run scripts/improvement.py control     frozen files unchanged; promotion, rejection and way back; who proposes never sees fresh cases
       uv run scripts/improvement.py show        one cycle from the reason to the way back
       uv run scripts/improvement.py freeze      write the checksums (before the first measured run only)
No model, no MVS, no bank, no cost; no installed skill is changed. Exit: 0 ok | 2 a control failed | 5 refused
"""
import argparse
import json
import sys
from unittest import mock

from mflib import improvement, improvementscript, jobs, skills
from mflib.improvement import Cycle, Refused
from mflib.improvementscript import worker

CHANGE = ["version 2: settings first, all references, exact limits"]
TWO = skills.sha(skills.SKILL / "2.md")
OWNER = improvement.rules()["owner"]


def start(proposed: bool = True) -> Cycle:
    cycle = Cycle(improvement.rules(), improvementscript.FIRST)
    if proposed:
        cycle.propose("proposer", 2, TWO, CHANGE, ["A1", "A2"])
    return cycle


def refused(act) -> bool:
    try:
        act()
    except Refused:
        return True
    return False


def good_cycle() -> Cycle:
    cycle = start()
    cycle.evaluate("judge", 2, TWO, worker(improvementscript.version_2))
    cycle.decide(OWNER, 2, True)
    return cycle


def way_checks() -> list[tuple[str, bool]]:
    cycle = good_cycle()
    checks = [("promotion: 1 of 4 right becomes 4 of 4, and the owner puts it in use", (cycle.version(2)["result"]["old"], cycle.version(2)["result"]["new"], cycle.active["version"]) == (1, 4, 2))]
    cycle.go_back(OWNER)
    checks.append(("way back: version 1 is in use, version 2 and its result stay readable", cycle.active["version"] == 1 and cycle.version(2)["status"] == improvement.ENDED and len(cycle.history) == 4))
    checks.append(("the original can still be worked with after the way back", improvementscript.version_1(improvement.Cases(cycle.book).read("proposer", "used")[0][2])["items"] == {"M5": ["amount differs", ["G1", "B1"]]}))
    for name, successor in (("no better than before", improvementscript.no_better), ("right only on the cases it knows", improvementscript.learned_by_heart), ("better, but breaks what was right", improvementscript.better_and_worse)):
        bad = start()
        result = bad.evaluate("judge", 2, TWO, worker(successor))
        checks.append((f"rejection: {name}: {result['old']} to {result['new']}, newly wrong {len(result['newly wrong'])}; not even the owner can put it in use", not result["met"] and refused(lambda b=bad: b.decide(OWNER, 2, True)) and bad.active["version"] == 1))
        bad.decide(OWNER, 2, False)
        checks.append((f"rejection: {name}: stays readable, can not come back", bad.version(2)["status"] == improvement.REJECTED and refused(lambda b=bad: b.decide(OWNER, 2, True))))
    return checks


def fence_checks() -> list[tuple[str, bool]]:
    cycle = start()
    checks = [("who proposes asks for the fresh cases: refused and written down", refused(lambda: cycle.cases.read("proposer", "fresh")) and cycle.cases.log[-1] == {"role": "proposer", "set": "fresh", "given": False})]
    checks.append(("a stranger gets nothing", refused(lambda: cycle.cases.read("agent", "used"))))
    checks.append(("who proposes does not judge", refused(lambda: cycle.evaluate("proposer", 2, TWO, worker(improvementscript.version_2)))))
    checks.append(("a text changed after the proposal is not judged", refused(lambda: cycle.evaluate("judge", 2, "0" * 64, worker(improvementscript.version_2)))))
    with mock.patch.object(improvement, "judge_digest", return_value="changed"):
        checks.append(("a changed scorer or rule stops the evaluation", refused(lambda: cycle.evaluate("judge", 2, TWO, worker(improvementscript.version_2)))))
    checks.append(("not judged: not in use", refused(lambda: cycle.decide(OWNER, 2, True)) and cycle.active["version"] == 1))
    checks.append(("the agent does not put its own version in use", all(refused(lambda r=r: good_judged().decide(r, 2, True)) for r in ("proposer", "judge", "agent"))))
    done = good_cycle()
    done.propose("proposer", 3, "3" * 64, ["another change"], ["A3"])
    checks.append(("fresh cases are fresh once", refused(lambda: done.evaluate("judge", 3, "3" * 64, worker(improvementscript.version_2)))))
    fresh = start(False)
    checks += [(f"proposal refused: {name}", refused(act)) for name, act in {
        "two changes at once": lambda: fresh.propose("proposer", 2, TWO, ["one", "two"], ["A1"]), "a reason from a fresh case": lambda: fresh.propose("proposer", 2, TWO, CHANGE, ["F1"]),
        "no reason": lambda: fresh.propose("proposer", 2, TWO, CHANGE, []), "an old number again": lambda: fresh.propose("proposer", 1, TWO, CHANGE, ["A1"])}.items()]
    checks.append(("only the owner goes back, and never before the first version", refused(lambda: good_cycle().go_back("proposer")) and refused(lambda: start().go_back(OWNER))))
    return checks


def good_judged() -> Cycle:
    cycle = start()
    cycle.evaluate("judge", 2, TWO, worker(improvementscript.version_2))
    return cycle


def key_checks() -> list[tuple[str, bool]]:
    """The expected results were written by hand; the calculation of plan 38 must agree."""
    found = []
    for name in ("used", "fresh"):
        units, key = skills.load(improvement.HOME / name)
        found.append((f"{name} cases: calculation and hand agree on {len(units)}", not any(skills.judge(improvementscript.version_2(u), u, key[u["id"]], skills.standard()) for u in units)))
    return found


def control() -> int:
    checks = [("frozen files unchanged", json.loads(improvement.FROZEN.read_text()) == improvement.checksums()), *key_checks(), *way_checks(), *fence_checks()]
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def show() -> int:
    print("SCRIPTED: no model proposed or worked anything.\n")
    cycle = good_cycle()
    for name, label in (("used", "used cases, the reason"), ("fresh", "fresh cases, the proof")):
        units, key = skills.load(improvement.HOME / name)
        print(f"{label}:")
        for u in units:
            before, after = (skills.judge(f(u), u, key[u["id"]], skills.standard()) for f in (improvementscript.version_1, improvementscript.version_2))
            print(f"    {u['name']}: version 1 {'right' if not before else '; '.join(before)} -> version 2 {'right' if not after else '; '.join(after)}")
    cycle.go_back(OWNER)
    print("\n" + "\n".join(cycle.history) + f"\nin use now: version {cycle.active['version']}")
    return jobs.OK


def freeze() -> int:
    if (improvement.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    improvement.FROZEN.write_text(json.dumps(improvement.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "freeze"])
    return {"control": control, "show": show, "freeze": freeze}[ap.parse_args().action]()


if __name__ == "__main__":
    sys.exit(main())
