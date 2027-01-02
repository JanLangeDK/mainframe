"""Ways of working compared: controls and sealed tasks (improvement plan 33; evaluation/process/README.md).

Usage: uv run scripts/process.py control        frozen files unchanged; right scripted runs accepted, every wrong one refused for its reason
       uv run scripts/process.py show B|C       events and scorecard of a scripted run of that arm
       uv run scripts/process.py private        the two sealed variants: built alike, and a second author came to the same results; prints counts only
       uv run scripts/process.py rehearse       the real runner with a scripted stand-in for the model: closed box, relay, clock, every way to end
       uv run scripts/process.py run            the next approved block, four paid runs; refused without approval (config.json: approved_blocks)
       uv run scripts/process.py freeze         write the checksums (before the first measured run only)
Only `run` uses a model and costs money. Exit: 0 ok | 2 a control or a check failed | 5 refused
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import blind
from mflib import evaluatorstore, jobs, legacyexport, process, procrun, procscript, rehearsal, relay

PRIVATE = evaluatorstore.PRIVATE / "process-1"
RUNS = evaluatorstore.PRIVATE / "runs"
CONFIG = process.HOME / "config.json"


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


def leaks(record: dict, messages: list[tuple[str, str]], v: dict) -> list[str]:
    """What a role was told although its stage does not give it."""
    request, asked = (process.HOME / "rehearsal/request.md").read_text()[:60], {e["topic"] for e in record["events"] if e["kind"] == "answer"}
    found = [f"{role} sees the request" for role, m in messages if role in ("designer", "implementer", "tester") and request in m]
    found += [f"{role} sees the answer to {d}, which nobody asked" for role, m in messages for d, p in v["open"].items() if d not in asked and p["answer"] in m]
    found += [f"{role} sees the reason of a case" for role, m in messages for c in v["cases"] if c["why"] in m]
    stages = {s["role"] + s["stage"]: s for s in process.arms()[record["arm"]]["stages"]}
    for s in stages.values():  # exactly what the treatment says, no more and no less
        first = next((m for role, m in messages if role == s["role"] and ("continues" not in s or "Now carry it out" in m)), None)
        if first and sorted(re.findall(r"^## (.+)$", first, re.M)) != sorted(s["gets"]):
            found.append(f"{s['stage']} gets something else than the treatment says")
    return found + [f"{role} sees more than six results" for role, m in messages if m.count('"result":') > 6] + [f"{role} sees labels" for role, m in messages if '"covers"' in m]


def rehearsed(arm: str, name: str) -> tuple[str, bool]:
    _, plan, limits, status, outcome, words = procscript.RUNS[name]
    folder, config = process.HOME / "rehearsal", json.loads(CONFIG.read_text())
    v = process.variant(folder)
    with blind.workplace() as d, procscript.Cast(v["cases"], plan) as cast:
        place = Path(d).resolve()
        (place / "record").mkdir()
        run = procrun.Run(arm, folder, config | {"limits": config["limits"] | limits}, place, place / "record", "control-key", cast.connection, "scripted")
        if plan.get("crash"):
            run.match = lambda _: 1 / 0
        record = run.go(f"{arm} {name}")
        found = leaks(record, cast.messages, v)
    s = process.score(record, v, process.arms()[arm])
    broken, needless = ([plan["broken"]] if "broken" in plan else []), int(bool(plan.get("needless")))
    told = s["measures"].get("rules broken", {}).get("value")
    fits = (s["status"], record["events"][-1]["outcome"]) == (status, outcome) and words in "; ".join(s["reasons"]) and not found
    if outcome == "delivered":
        fits = fits and told == broken and s["measures"]["needless questions"]["value"] == needless
    only_that = status == "accepted" or all(r.startswith("ended with") or "cases wrong" in r for r in s["reasons"])
    return f"{arm} {name}: {s['status']}, {outcome}" + ("" if fits and only_that else f" <- {record['events'][-1]['outcome']} {s['reasons']} {found}"), fits and only_that


def rehearse() -> int:
    wanted = [(arm, name) for name, row in procscript.RUNS.items() for arm in row[0]]
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda w: rehearsed(*w), wanted))
    print("\n".join(f"{'ok    ' if ok else 'FAILED'} {name}" for name, ok in rows))
    print(f"{sum(ok for _, ok in rows)} of {len(rows)} rehearsals as they must be. Scripted stand-in, no model, no cost")
    return jobs.OK if all(ok for _, ok in rows) else jobs.FAILED


def block() -> int:
    """One block in the fixed order. It ends early when a run was invalid because an arm left its box."""
    config, used = json.loads(CONFIG.read_text()), list(RUNS.glob("process-*"))
    reasons = [*evaluatorstore.problems(), *(["every approved block is used"] if len(used) >= config["approved_blocks"] else []),
               *(["the frozen files were changed"] if json.loads(process.FROZEN.read_text()) != process.checksums() else []),
               *(["X and Y are used, a further block needs fresh variants"] if used else []),
               *(["there are changes that are not committed"] if legacyexport.git("status", "--porcelain") else [])]
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not reasons and not (re.fullmatch(r"[\w-]+", key) and relay.model_known(key, config["model"])):
        reasons = ["the provider does not accept the key for this model (nothing was used up)"]
    if reasons:
        print("refused: " + "; ".join(reasons), file=sys.stderr)
        return jobs.USAGE
    os.umask(0o077)
    (folder := RUNS / f"process-{len(used) + 1}").mkdir(parents=True)  # fails when another start was faster
    for n, (variant, arm) in enumerate(json.loads((process.HOME / "treatments.json").read_text())["block_order"], 1):
        (record := folder / f"{n}-{variant}{arm}").mkdir(parents=True)
        with blind.workplace() as d:
            run = procrun.Run(arm, PRIVATE / variant, config, Path(d).resolve(), record, key, relay.anthropic, "measured")
            s = process.score(run.go(record.name), run.v, process.arms()[arm])
        (record / "score.json").write_text(json.dumps(s | {"provisional": "until a person has read every match in beside.json"}, indent=1) + "\n")
        print(f"{record.name}: {s['status']}, hidden right {s['measures'].get('hidden cases right', {}).get('value')}, at most {run.way.spent + run.side.spent:.2f} USD", flush=True)
        if run.outside:
            print("stopped: a role tried to leave its box")
            return jobs.FAILED
    print("provisional: a person must read every match (beside.json) before these numbers are used")
    return jobs.OK


def freeze() -> int:
    if (process.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    process.FROZEN.write_text(json.dumps(process.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "private", "rehearse", "run", "freeze"])
    ap.add_argument("arm", nargs="?", choices=["B", "C"], default="C")
    a = ap.parse_args()
    return show(a.arm) if a.action == "show" else {"control": control, "private": private, "rehearse": rehearse, "run": block, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
