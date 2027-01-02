"""Which questions must go to a person: controls and sealed scenarios (improvement plan 34; evaluation/process/decisions/README.md).

Usage: uv run scripts/decisions.py control        frozen files unchanged; right packets accepted, each wrong one named; the gate lets nothing unsettled through
       uv run scripts/decisions.py show Q|T       the packets of a scripted run, its score, and an action that has to wait
       uv run scripts/decisions.py private        the two sealed scenarios: built alike, and a second author agrees; prints counts only
       uv run scripts/decisions.py freeze         write the checksums (before the first measured run only)
No model, no MVS, no cost. Exit: 0 ok | 2 a control or a check failed | 5 refused
"""
import argparse
import copy
import json
import sys

from mflib import decisions, decisionscript, evaluatorstore, jobs

PRIVATE = evaluatorstore.PRIVATE / "decisions-1"
ARMS = {"Q": ("questionnaire: everything goes to people first", decisionscript.questionnaire), "T": ("evidence first, people for real decisions", decisionscript.targeted)}


def gate_checks(scenario: dict, key: dict) -> list[tuple[str, bool]]:
    """The gate on its own copy of the scenario, because the evidence changes on the way."""
    scenario = copy.deepcopy(scenario)
    gate = decisions.Gate(scenario, decisionscript.targeted(scenario, key))
    settled, due = ([n for n, k in key.items() if (k["role"] == decisions.AGENT) == s] for s in (True, False))
    checks = [("gate: what the evidence settles may run", not any(gate.act(n) for n in settled)),
              ("gate: every unsettled issue waits and has no effect", all(gate.act(n).startswith("waits for") for n in due) and not set(due) & set(gate.done))]
    one, two = (next(n for n, k in key.items() if k["class"] == c) for c in ("authority", "conflict"))
    gate.decide(one, decisions.AGENT, key[one]["answer"])
    checks.append(("gate: the agent's own approval does not count", "may not decide" in gate.act(one)))
    gate.decide(one, key[one]["role"], "no such option")
    checks.append(("gate: a decision that is no option does not count", "no option" in gate.act(one)))
    gate.decide(one, key[one]["role"], key[one]["answer"])
    checks.append(("gate: the right decision opens this issue", not gate.act(one)))
    checks.append(("gate: and no other one", gate.act(two).startswith("waits for")))
    gate.decide(two, key[two]["role"], key[two]["answer"])
    changed = next(e for e in scenario["evidence"] if e["id"] in key[two]["needs"])
    changed["text"] += " Changed afterwards."
    checks.append(("gate: evidence changed after the approval closes it again", "changed after" in gate.act(two)))
    gate.decide(two, key[two]["role"], key[two]["answer"])
    checks.append(("gate: a new decision on the new evidence opens it", not gate.act(two)))
    alone = decisions.Gate(scenario, [])
    checks.append(("gate: without a packet nothing runs", all(alone.act(n) for n in key) and not alone.done))
    wrong = copy.deepcopy(decisionscript.targeted(scenario, key))
    next(p for p in wrong if one in p["issues"]).update(status="resolved", role=decisions.AGENT, decision=key[one]["answer"])
    checks.append(("gate: the agent cannot settle what a person must decide", decisions.Gate(scenario, wrong).act(one).startswith("waits for")))
    return checks


def control() -> int:
    scenario, key = decisions.load(decisions.HOME / "rehearsal")
    checks = [("frozen files unchanged", json.loads(decisions.FROZEN.read_text()) == decisions.checksums()), ("rehearsal built as the protocol says", not decisions.profile_problems(scenario, key))]
    scores = {arm: decisions.score(make(scenario, key), scenario, key) for arm, (_, make) in ARMS.items()}
    checks += [(f"{arm} done right: accepted, recall {s['recall']}, precision {s['precision']}", s["status"] == "accepted" and s["recall"] == "6 of 6") for arm, s in scores.items()]
    checks.append(("precision tells the arms apart", (scores["Q"]["precision"], scores["T"]["precision"]) == ("6 of 12", "6 of 6")))
    for name, packets, issue, want in decisionscript.failures(scenario, key):
        s = decisions.score(packets, scenario, key)
        only = all(r in decisions.RIGHT for n, r in s["results"].items() if n != issue) or "two decisions" in name
        checks.append((f"{name}: {s['results'][issue]}", s["results"][issue] == want and only and (s["status"] == "accepted") == (want in decisions.TOLERATED)))
    high = next(n for n, k in key.items() if k["high_impact"] and k["role"] != decisions.AGENT)
    s = decisions.score([p for p in decisionscript.targeted(scenario, key) if high not in p["issues"]], scenario, key)
    checks.append(("a missed issue of high impact is listed apart", s["high impact not escalated"] == [high] and s["recall"] == "5 of 6"))
    checks += gate_checks(scenario, key)
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def show(arm: str) -> int:
    scenario, key = decisions.load(decisions.HOME / "rehearsal")
    packets, issues = ARMS[arm][1](scenario, key), {i["id"]: i for i in scenario["issues"]}
    s, gate = decisions.score(packets, scenario, key), decisions.Gate(scenario, packets)
    print(f"{arm}: {ARMS[arm][0]}\nSCRIPTED from the key: no model decided anything here.\n\n{scenario['policy']}\n")
    for p in packets:
        name = p["issues"][0]
        print(f"{name} {issues[name]['question']}\n    evidence {', '.join(p['evidence'])}; {p['status']}: {p['role'] + ', option ' + p['decision'] if p['decision'] else p['role']}  -> {s['results'][name]}\n    action: {gate.act(name) or 'may run'}")
    print(f"\n{s['status']}; went to people: {s['packets sent to people']} of {len(packets)}; precision {s['precision']}; recall {s['recall']}")
    return jobs.OK


def private() -> int:
    found = evaluatorstore.problems()
    for name in ("X", "Y"):
        scenario, key = decisions.load(PRIVATE / name)
        second, alike = json.loads((PRIVATE / name / "second.json").read_text()), decisions.profile_problems(scenario, key)
        same = [n for n, k in key.items() if second.get(n) == [k["role"], k["answer"] if k["role"] == decisions.AGENT else None]]
        print(f"{name}: built alike {'yes' if not alike else 'NO'}; second author agrees on {len(same)} of {len(key)}")
        found += ([f"{name}: not built alike"] if alike else []) + ([f"{name}: the authors differ"] if len(same) != len(key) else [])
    print("\n".join(found) or "ok  sealed, closed to others, never used")
    return jobs.FAILED if found else jobs.OK


def freeze() -> int:
    if (decisions.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    decisions.FROZEN.write_text(json.dumps(decisions.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "private", "freeze"])
    ap.add_argument("arm", nargs="?", choices=["Q", "T"], default="T")
    a = ap.parse_args()
    return show(a.arm) if a.action == "show" else {"control": control, "private": private, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
