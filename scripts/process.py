"""Ways of working compared: controls and sealed tasks (improvement plan 33; evaluation/process/README.md).

Usage: uv run scripts/process.py control        frozen files unchanged; right scripted runs accepted, every wrong one refused for its reason
       uv run scripts/process.py show B|C       events and scorecard of a scripted run of that arm
       uv run scripts/process.py private        the two sealed variants: built alike, and a second author came to the same results; prints counts only
       uv run scripts/process.py rehearse       the real runner with a scripted stand-in for the model: closed box, relay, clock, every way to end
       uv run scripts/process.py run            the next approved block, four paid runs; refused without approval (config.json: approved_blocks)
       uv run scripts/process.py try            how hard is the harder task? each arm once, two paid runs that never count; refused without approval (approved_tries)
       uv run scripts/process.py freeze         write the checksums (only before the first measured run of this version)
Only `run` and `try` use a model and cost money. Exit: 0 ok | 2 a control or a check failed | 5 refused
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import blind
from mflib import evaluatorstore, harder, jobs, legacyexport, process, procrun, procscript, rehearsal, relay

PRIVATE = evaluatorstore.PRIVATE / "process-1"
RUNS = evaluatorstore.PRIVATE / "runs"
CONFIG = process.HOME / "config.json"
ANSWERS = {"rehearsal": rehearsal.answers, "harder": harder.answers}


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
    checks += harder_checks()
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
        bad += [] if ok else [name]
    print(f"{len(checks) - len(bad)} of {len(checks)} controls as they must be. They say nothing about B and C; measured runs: RESULTS.md")
    return jobs.FAILED if bad else jobs.OK


def harder_checks() -> list[tuple[str, bool]]:
    """The expected results are a second author's; `mflib/harder.py` calculates them again."""
    v = process.variant(process.HOME / "harder")
    wrong = process.wrong_cases(harder.answers(v["cases"]), v["cases"])
    checks = [("harder task built as the protocol says", not process.profile_problems(v, "harder")), (f"harder task: two calculations agree on {len(v['cases']) - len(wrong)} of {len(v['cases'])}", not wrong)]
    return checks + [(f"harder task: {r} read wrongly is named", process.broken_rules(harder.answers(v["cases"], r), v) == [r]) for r in sum(process.rules(v), [])]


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
    print("\n".join(found) or "ok  sealed and closed to others; X and Y were used in block 1")
    return jobs.FAILED if found else jobs.OK


def leaks(record: dict, messages: list[tuple[str, str]], v: dict, task: str) -> list[str]:
    """What a role was told although its stage does not give it."""
    request, asked = (process.HOME / task / "request.md").read_text()[:60], {e["topic"] for e in record["events"] if e["kind"] == "answer"}
    found = [f"{role} sees the request" for role, m in messages if role in ("designer", "implementer", "tester") and request in m]
    found += [f"{role} sees the answer to {d}, which nobody asked" for role, m in messages for d, p in v["open"].items() if d not in asked and p["answer"] in m]
    found += [f"{role} sees the reason of a case" for role, m in messages for c in v["cases"] if c["why"] in m]
    stages = {s["role"] + s["stage"]: s for s in process.arms()[record["arm"]]["stages"]}
    for s in stages.values():  # exactly what the treatment says, no more and no less
        first = next((m for role, m in messages if role == s["role"] and ("continues" not in s or "Now carry it out" in m)), None)
        if first and sorted(re.findall(r"^## (.+)$", first, re.M)) != sorted(s["gets"]):
            found.append(f"{s['stage']} gets something else than the treatment says")
    return found + [f"{role} sees more results than the examples" for role, m in messages if m.count('"result":') > sum(c["given"] for c in v["cases"])] + [f"{role} sees labels" for role, m in messages if '"covers"' in m]


def rehearsed(arm: str, name: str, task: str) -> tuple[str, bool]:
    _, plan, limits, status, outcome, words = procscript.RUNS[name]
    folder, config = process.HOME / task, json.loads(CONFIG.read_text())
    v = process.variant(folder)
    with blind.workplace() as d, procscript.Cast(v["cases"], plan, points(v, task), ANSWERS[task]) as cast:
        place = Path(d).resolve()
        (place / "record").mkdir()
        run = procrun.Run(arm, folder, config | {"limits": config["limits"] | limits}, place, place / "record", "control-key", cast.connection, "scripted")
        if plan.get("crash"):
            run.match = lambda _: 1 / 0
        record = run.go(f"{arm} {name}")
        found = leaks(record, cast.messages, v, task)
    s = process.score(record, v, process.arms()[arm])
    broken, needless = ([plan["broken"]] if "broken" in plan else []), int(bool(plan.get("needless")))
    told = s["measures"].get("rules broken", {}).get("value")
    fits = (s["status"], record["events"][-1]["outcome"]) == (status, outcome) and words in "; ".join(s["reasons"]) and not found
    if outcome == "delivered":
        fits = fits and told == broken and s["measures"]["needless questions"]["value"] == needless
    only_that = status == "accepted" or all(r.startswith("ended with") or "cases wrong" in r for r in s["reasons"])
    return f"{task} {arm} {name}: {s['status']}, {outcome}" + ("" if fits and only_that else f" <- {record['events'][-1]['outcome']} {s['reasons']} {found}"), fits and only_that


def points(v: dict, task: str) -> dict:
    return procscript.OPEN if task == "rehearsal" else {d: p["question"] for d, p in v["open"].items()}


def rehearse() -> int:
    wanted = [(arm, name, "rehearsal") for name, row in procscript.RUNS.items() for arm in row[0]] + [(arm, name, "harder") for name in procscript.HARDER for arm in "BC"]
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda w: rehearsed(*w), wanted))
    print("\n".join(f"{'ok    ' if ok else 'FAILED'} {name}" for name, ok in rows))
    print(f"{sum(ok for _, ok in rows)} of {len(rows)} rehearsals as they must be. Scripted stand-in, no model, no cost")
    return jobs.OK if all(ok for _, ok in rows) else jobs.FAILED


def runs_of(kind: str) -> list[Path]:
    """What was already run in this version of the protocol. Approvals count per version."""
    return list(RUNS.glob(f"{kind}-v{json.loads(CONFIG.read_text())['version']}-*"))


def new_folder(kind: str, used: list[Path]) -> Path:
    return RUNS / f"{kind}-v{json.loads(CONFIG.read_text())['version']}-{len(used) + 1}"


def refusals(config: dict, used: bool) -> list[str]:
    """Why nothing paid may start. The provider is asked last; that costs nothing."""
    reasons = [*evaluatorstore.problems(), *(["everything that was approved is used"] if used else []),
               *(["the approval is for another version"] if config["approved_for_version"] != config["version"] else []),
               *(["the frozen files were changed"] if json.loads(process.FROZEN.read_text()) != process.checksums() else []),
               *(["there are changes that are not committed"] if legacyexport.git("status", "--porcelain") else [])]
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not reasons and not (re.fullmatch(r"[\w-]+", key) and relay.model_known(key, config["model"])):
        reasons = ["the provider does not accept the key for this model (nothing was used up)"]
    return reasons


def carry_out(folder: Path, order: list, source: Path, config: dict) -> tuple[list[dict], bool]:
    """The paid runs in their order: their scores, and whether every arm stayed in its box. It ends when one did not."""
    os.umask(0o077)
    folder.mkdir(parents=True)  # fails when another start was faster
    scores = []
    for n, (variant, arm) in enumerate(order, 1):
        (record := folder / f"{n}-{variant}{arm}").mkdir()
        with blind.workplace() as d:
            run = procrun.Run(arm, source / variant, config, Path(d).resolve(), record, os.environ["ANTHROPIC_API_KEY"], relay.anthropic, "measured")
            s = process.score(run.go(record.name), run.v, process.arms()[arm])
        (record / "score.json").write_text(json.dumps(s | {"provisional": "until a person has read every match in beside.json"}, indent=1) + "\n")
        scores.append(s)
        print(f"{record.name}: {s['status']}, hidden right {s['measures'].get('hidden cases right', {}).get('value')}, at most {run.way.spent + run.side.spent:.2f} USD", flush=True)
        if run.outside:
            print("stopped: a role tried to leave its box")
            return scores, False
    return scores, True


def refused(reasons: list[str]) -> int:
    print("refused: " + "; ".join(reasons), file=sys.stderr)
    return jobs.USAGE


def block() -> int:
    """One block in the fixed order."""
    config, used = json.loads(CONFIG.read_text()), runs_of("block")
    order = json.loads((process.HOME / "treatments.json").read_text())["block_order"]
    reasons = refusals(config, len(used) >= config["approved_blocks"]) + (["a further block needs variants and an order of its own"] if used else [])
    if not reasons and any(process.profile_problems(process.variant(PRIVATE / name), "harder") for name, _ in order):
        reasons = ["there are no fresh sealed variants of the harder task"]
    if reasons:
        return refused(reasons)
    _, inside = carry_out(new_folder("block", used), order, PRIVATE, config)
    print("provisional: a person must read every match (beside.json) before these numbers are used")
    return jobs.OK if inside else jobs.FAILED


def difficulty(scores: list[dict], config: dict) -> str:
    """Judged on both arms together, so that the choice of the task favours neither."""
    low, high = config["difficulty"]["from"], config["difficulty"]["to"]
    nothing_right = f"{process.SHAPES['harder'][2]} of {process.SHAPES['harder'][2]} cases wrong"  # no answers at all: the form failed, not the task
    ended = [all(r == "ended with failed" or ("cases wrong" in r and nothing_right not in r) for r in s["reasons"]) for s in scores]
    if ended != [True, True]:
        return "no verdict: a run was stopped, left no answers or did not keep its way of working"
    counts = [s["measures"]["counts for H1"]["value"] for s in scores]
    unasked = {d for s in scores for d in s["measures"]["open points not asked"]["value"]}
    verdict = "too hard" if sum(counts) < low else "too easy" if sum(counts) > high else "fits" if len(unasked) >= config["difficulty"]["unasked"] else "hangs on too few points"
    return f"{sum(counts)} of {2 * process.SHAPES['harder'][3]} hidden cases right, {len(unasked)} open points not asked by one arm or both: {verdict}"


def try_it() -> int:
    config, used = json.loads(CONFIG.read_text()), runs_of("try")
    if reasons := refusals(config, len(used) >= config["approved_tries"]):
        return refused(reasons)
    scores, inside = carry_out(new_folder("try", used), [["harder", "B"], ["harder", "C"]], process.HOME, config)
    print(difficulty(scores, config) + ". A try never counts as a result about B and C")
    return jobs.OK if inside else jobs.FAILED


def freeze() -> int:
    """Not after a paid run of this version, a try included: whatever changes then is a new version."""
    if runs_of("try") or runs_of("block"):
        print("refused: this version was run, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    process.FROZEN.write_text(json.dumps(process.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "private", "rehearse", "run", "try", "freeze"])
    ap.add_argument("arm", nargs="?", choices=["B", "C"], default="C")
    a = ap.parse_args()
    return show(a.arm) if a.action == "show" else {"control": control, "private": private, "rehearse": rehearse, "run": block, "try": try_it, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
