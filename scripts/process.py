"""Ways of working compared: controls and sealed tasks (improvement plan 33; evaluation/process/README.md).

Usage: uv run scripts/process.py control        frozen files unchanged; right scripted runs accepted, every wrong one refused for its reason
       uv run scripts/process.py show B|C       events and scorecard of a scripted run of that arm
       uv run scripts/process.py private        the two sealed variants: built alike, and a second author came to the same results; prints counts only
       uv run scripts/process.py freeze         write the checksums (before the first measured run only)
No model, no MVS, no cost. Exit: 0 ok | 2 a control or a check failed | 5 refused
"""
import argparse
import json
import sys

from mflib import evaluatorstore, jobs, process, rehearsal

PRIVATE = evaluatorstore.PRIVATE / "process-1"


def control() -> int:
    v, arms, bad = process.variant(process.HOME / "rehearsal"), process.arms(), []
    frozen = json.loads(process.FROZEN.read_text()) == process.checksums()
    checks = [("frozen files unchanged", frozen), ("rehearsal built as the protocol says", not process.profile_problems(v)),
              ("arm A has no stages of its own and no result", "stages" not in arms["A"] and arms["A"]["status"].startswith(process.MISSING))]
    mine = rehearsal.answers(v["cases"])
    decides = lambda c: [r for r in process.STATED + process.OPEN if rehearsal.fee(c["input"], r) != c["expected"]]
    checks.append(("every case names exactly the rules that decide it", all(decides(c) == c["covers"] for c in v["cases"])))
    checks.append((f"second calculation agrees with {len(v['cases']) - len(process.wrong_cases(mine, v['cases']))} of {len(v['cases'])} expected results", not process.wrong_cases(mine, v["cases"])))
    for arm in "BC":
        stages = arms[arm]["stages"]
        runs = [rehearsal.good(arm, stages, v["cases"]), rehearsal.reworked(arm, stages, v["cases"])]
        scores = [process.score(r, v, arms[arm]) for r in runs]
        checks += [(f"{s['run']}: accepted", s["status"] == "accepted") for s in scores]
        checks.append((f"{arm}: nothing of a scripted run is comparable", not process.comparable(*[process.score({**r, "tokens": 100}, v, arms[arm]) for r in runs])))
        for name, record, words in rehearsal.failures(arm, stages, v["cases"]):
            s = process.score(record, v, arms[arm])
            rule = name.split()[0] if name.endswith("read wrongly") else None
            named = rule is None or s["measures"]["rules broken"]["value"] == [rule]
            checks.append((f"{arm} {name}: refused", s["status"] == "not accepted" and any(words in r for r in s["reasons"]) and named))
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
        bad += [] if ok else [name]
    print(f"{len(checks) - len(bad)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.FAILED if bad else jobs.OK


def show(arm: str) -> int:
    v, a = process.variant(process.HOME / "rehearsal"), process.arms()[arm]
    record = rehearsal.reworked(arm, a["stages"], v["cases"])
    print(f"{arm}: {a['name']}\nSCRIPTED: these times are invented, no person or model worked.\n")
    for e in record["events"]:
        print(f"{e['n']:>3} {e['t']:>5} s  {e['stage']:<15}{e['role']:<12}{e['kind']:<9} {e.get('to') or e.get('topic') or e.get('result') or e.get('outcome') or ''}")
    s = process.score(record, v, a)
    print(f"\n{s['status']}" + "".join(f"\n  {r}" for r in s["reasons"]))
    for m, x in s["measures"].items():
        print(f"  {m:<24}{'-' if x['value'] is None else x['value']!s:<24}{x['kind']}")
    return jobs.OK


def private() -> int:
    found = evaluatorstore.problems()
    for name in ("X", "Y"):
        v = process.variant(PRIVATE / name)
        second = json.loads((PRIVATE / name / "second.json").read_text())
        alike, wrong = process.profile_problems(v), process.wrong_cases(second, v["cases"])
        print(f"{name}: built alike {'yes' if not alike else 'NO'}; second author agrees on {len(v['cases']) - len(wrong)} of {len(v['cases'])}")
        found += [f"{name}: {p}" for p in alike] + ([f"{name}: results differ"] if wrong else [])
    print("\n".join(found) or "ok  sealed, closed to others, never used")
    return jobs.FAILED if found else jobs.OK


def freeze() -> int:
    if (process.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    process.FROZEN.write_text(json.dumps(process.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "private", "freeze"])
    ap.add_argument("arm", nargs="?", choices=["B", "C"], default="C")
    a = ap.parse_args()
    return show(a.arm) if a.action == "show" else {"control": control, "private": private, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
