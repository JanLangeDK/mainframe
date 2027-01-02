"""One controlled improvement of a way of working (improvement plan 40; evaluation/process/improvement/README.md).

Usage: uv run scripts/improvement.py control     frozen files unchanged; promotion, rejection and way back; who proposes never sees fresh cases
       uv run scripts/improvement.py show        one cycle from the reason to the way back
       uv run scripts/improvement.py freeze      write the checksums (before the first measured run only)
No model, no MVS, no bank, no cost; no installed skill is changed. Exit: 0 ok | 2 a control failed | 5 refused
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from mflib import improvement, jobs, skills
from mflib import improvementscript as script
from mflib.improvement import Cycle, Refused
from mflib.improvementscript import worker

OWNER = improvement.rules()["owner"]
GOOD = worker(script.both_lists)


def start(proposed: bool = True) -> Cycle:
    cycle = Cycle(improvement.rules(), script.FIRST)
    if proposed:
        cycle.propose("proposer", 2, script.SECOND, [script.CHANGE], ["A2"])
    return cycle


def refused(act) -> bool:
    try:
        act()
    except Refused:
        return True
    return False


def judged(successor=script.both_lists) -> Cycle:
    cycle = start()
    cycle.evaluate("judge", 2, worker(successor))
    return cycle


def good_cycle() -> Cycle:
    cycle = judged()
    cycle.decide(OWNER, 2, True)
    return cycle


def way_checks() -> list[tuple[str, bool]]:
    cycle = good_cycle()
    result = cycle.version(2)["result"]
    checks = [(f"promotion: one change, {result['old']} to {result['new']} of 4 right, and the owner puts it in use", (result["old"], result["new"], cycle.active) == (1, 2, 2))]
    cycle = Cycle.resume(cycle.save())
    cycle.go_back(OWNER)
    checks.append(("way back, after a restart from what was written down: version 1 in use, version 2 with text and result still readable",
                   cycle.active == 1 and cycle.version(1)["text"] == script.FIRST and cycle.version(2)["result"] == result and cycle.version(2)["text"] == script.SECOND and len(cycle.history) == 4))
    for name, successor in (("no better than before", script.version_1), ("right only on the cases it knows", script.learned_by_heart), ("better, but breaks what was right", script.better_and_worse)):
        bad = judged(successor)
        r = bad.version(2)["result"]
        checks.append((f"rejection: {name}: {r['old']} to {r['new']}, newly wrong {len(r['newly wrong'])}; not even the owner can put it in use", not r["met"] and refused(lambda b=bad: b.decide(OWNER, 2, True)) and bad.active == 1))
        bad.decide(OWNER, 2, False)
        checks.append((f"rejection: {name}: stays readable, can not come back", bad.version(2)["status"] == improvement.REJECTED and refused(lambda b=bad: b.decide(OWNER, 2, True))))
    severe = improvement.compare({"a": ["a wrong result"], "b": ["a wrong result"]}, {"a": [], "b": improvement.rules()["severe"]}, improvement.rules())
    checks.append(("rejection: more right, but a new severe mistake", severe["new"] > severe["old"] and not severe["met"]))
    return checks


def broken_off() -> bool:
    cycle = start()
    try:
        cycle.evaluate("judge", 2, worker(script.breaks_off))
    except TimeoutError:
        return "broken off" in cycle.history[-1] and refused(lambda: cycle.evaluate("judge", 2, GOOD)) and refused(lambda: cycle.decide(OWNER, 2, True))
    return False


def changed_file(cycle: Cycle, name: str) -> bool:
    """The cycle goes on with a copy of its folder in which one file has one more blank."""
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "improvement"
        shutil.copytree(improvement.HOME, home)
        (home / name).write_text((home / name).read_text() + " ")
        with mock.patch.object(improvement, "HOME", home):
            return refused(lambda: cycle.evaluate("judge", 2, GOOD))


def fence_checks() -> list[tuple[str, bool]]:
    cycle = start()
    checks = [("who proposes asks for the fresh cases: refused and written down", refused(lambda: cycle.read("proposer", "fresh")) and cycle.history[-1] == "proposer: refused: may not read the fresh cases")]
    checks.append(("a stranger gets nothing", refused(lambda: cycle.read("agent", "used"))))
    checks.append(("who may see fresh cases does not propose", all(refused(lambda r=r: start(False).propose(r, 2, script.SECOND, [script.CHANGE], ["A2"])) for r in ("judge", "curator", OWNER))))
    checks.append(("who proposes does not judge, nor does the curator or the owner", all(refused(lambda r=r: cycle.evaluate(r, 2, GOOD)) for r in ("proposer", "curator", OWNER))))
    copy_of_it = cycle.version(2)
    copy_of_it["status"], copy_of_it["text"] = improvement.ACTIVE, "other"
    checks.append(("changing what was handed out changes nothing", cycle.version(2)["status"] == improvement.OPEN and cycle.version(2)["text"] == script.SECOND))
    forged = json.loads(cycle.save())
    forged["versions"][1]["text"] = "another text"
    checks.append(("a text changed after the proposal is not judged", refused(lambda: Cycle.resume(json.dumps(forged)).evaluate("judge", 2, GOOD))))
    worse = json.loads(cycle.save())
    worse["versions"][0]["text"] = "a worse text"
    checks.append(("nor is it compared with a changed text of the version before", refused(lambda: Cycle.resume(json.dumps(worse)).evaluate("judge", 2, GOOD))))
    easier = json.loads(cycle.save())
    easier["book"]["rule"]["more_right"] = 0
    checks.append(("a rule made easier after the start stops the judgement", refused(lambda: Cycle.resume(json.dumps(easier)).evaluate("judge", 2, GOOD))))
    for name in ("fresh/key.json", "used/units.json"):
        checks.append((f"changed after the start: {name}: no judgement", changed_file(cycle, name)))
    checks.append(("the judge gets the fresh cases only by judging; the curator's look at them is written down", refused(lambda: cycle.read("judge", "fresh")) and bool(cycle.read("curator", "fresh")) and cycle.history[-1] == "curator: reads the fresh cases"))
    forged = json.loads(judged().save())
    forged["versions"][1]["text"] = "another text"
    checks.append(("a text changed after the judgement does not get into use", refused(lambda: Cycle.resume(json.dumps(forged)).decide(OWNER, 2, True))))
    forged = json.loads(good_cycle().save())
    forged["versions"][0]["text"] = "another text"
    checks.append(("no way back to a changed text", refused(lambda: Cycle.resume(json.dumps(forged)).go_back(OWNER))))
    checks.append(("not judged: not in use", refused(lambda: cycle.decide(OWNER, 2, True)) and cycle.active == 1))
    checks.append(("nobody but the owner puts a version in use", all(refused(lambda r=r: judged().decide(r, 2, True)) for r in ("proposer", "judge", "curator", "agent"))))
    checks.append(("a judgement that breaks off has used the cases up, and the proposal has failed", broken_off()))
    done = good_cycle()
    checks.append(("used-up cases: closed to the proposer until the curator releases them", refused(lambda: done.read("proposer", "fresh")) and refused(lambda: done.release("proposer")) and done.release("curator") is None and bool(done.read("proposer", "fresh"))))
    done.propose("proposer", 3, script.SECOND + "\nMore.\n", ["another change"], ["A3"])
    checks.append(("fresh cases are fresh once", refused(lambda: done.evaluate("judge", 3, GOOD))))
    for name, args in {"two changes at once": (2, script.SECOND, ["one", "two"], ["A2"]), "a reason from a fresh case": (2, script.SECOND, [script.CHANGE], ["F1"]), "no reason": (2, script.SECOND, [script.CHANGE], []),
                       "an old number again": (1, script.SECOND, [script.CHANGE], ["A2"]), "no text": (2, "", [script.CHANGE], ["A2"]), "the old text as a new version": (2, script.FIRST, [script.CHANGE], ["A2"])}.items():
        checks.append((f"proposal refused: {name}", refused(lambda a=args: start(False).propose("proposer", *a))))
    checks.append(("only the owner goes back, and never before the first version", refused(lambda: good_cycle().go_back("proposer")) and refused(lambda: start().go_back(OWNER))))
    return checks


def key_checks() -> list[tuple[str, bool]]:
    """The expected results were written by hand; the calculation of plan 38 must agree."""
    found = []
    for name in ("used", "fresh"):
        units, key = skills.load(improvement.HOME / name)
        found.append((f"{name} cases: calculation and hand agree on {len(units)}", not any(skills.judge(script.right(u), u, key[u["id"]], skills.standard()) for u in units)))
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
            before, after = (skills.judge(f(u), u, key[u["id"]], skills.standard()) for f in (script.version_1, script.both_lists))
            print(f"    {u['name']}: version 1 {'right' if not before else '; '.join(before)} -> version 2 {'right' if not after else '; '.join(after)}")
    cycle.go_back(OWNER)
    print("\n" + "\n".join(cycle.history) + f"\nin use now: version {cycle.active}")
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
