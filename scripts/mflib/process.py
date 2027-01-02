"""Event records of a way of working, and the one oracle for all of them (improvement plan 33; evaluation/process/PROTOCOL.md).

A record is {run, arm, variant, clock, tokens, cost_usd, answers, events}. An event is {n, t, kind, stage, role, by} and, by kind, seconds, to, topic, result, outcome.
`t` is when it ended, in seconds after the start; `by` names the context (person or session) that did it. Nothing here runs code of a model.
"""
import hashlib
import json

from . import config

HOME = config.REPO / "evaluation" / "process"
FROZEN = HOME / "frozen.json"
STATED, OPEN = ("S1", "S2", "S3", "S4"), ("D1", "D2", "D3")
MEASURED, SIMULATED, MISSING = "measured", "simulated", "unavailable"


def arms() -> dict:
    return json.loads((HOME / "treatments.json").read_text())["arms"]


def variant(folder) -> dict:
    owner, cases = (json.loads((folder / f"{n}.json").read_text()) for n in ("owner", "cases"))
    return {"name": owner["variant"], "open": owner["open"], "stated": owner["stated"], "cases": cases["cases"]}


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    files.append(config.REPO / "scripts/mflib/process.py")  # the scoring rules
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def profile_problems(v: dict) -> list[str]:
    """Is the variant built like the others? Same number of rules, open points, cases and examples."""
    cases, found = v["cases"], []
    hidden = [c for c in cases if not c["given"]]
    if (sorted(v["stated"]), sorted(v["open"])) != (list(STATED), list(OPEN)):
        found.append("not four stated rules and three open points")
    if (len(cases), len(hidden), len({c["id"] for c in cases})) != (20, 14, 20):
        found.append("not 20 cases with 14 hidden")
    if any(set(c["covers"]) & set(OPEN) for c in cases if c["given"]):
        found.append("an example shows an open point")
    found += [f"{r}: fewer than 2 cases" for r in STATED if sum(r in c["covers"] for c in cases) < 2]
    found += [f"{d}: fewer than 3 hidden cases" for d in OPEN if sum(d in c["covers"] for c in hidden) < 3]
    if len({json.dumps(c["input"], sort_keys=True) for c in cases}) != len(cases):
        found.append("the same input twice")
    return found


def event_problems(record: dict, stages: list[dict]) -> list[str]:
    """What makes the record incomplete or untrue, in the order of the events."""
    events, found = record["events"], []
    names = [s["stage"] for s in stages]
    if [e["n"] for e in events] != list(range(1, len(events) + 1)):
        found.append("events missing or double")
    if any(a["t"] > b["t"] for a, b in zip(events, events[1:])):
        found.append("the clock runs backwards")
    if [e["n"] for e in events if e["kind"] == "start"] != [1] or [e["n"] for e in events if e["kind"] == "finish"] != [len(events)]:
        found.append("not one start at the beginning and one finish at the end")
    at, asked, answered, verdict, makers = 0, [], [], None, set()
    for e in events:
        if e["kind"] == "handover" and names.index(e["stage"]) < at:
            found.append(f"event {e['n']}: handover from {e['stage']} twice")
            continue
        if e["stage"] != names[at]:
            found.append(f"event {e['n']}: in {e['stage']} without a handover from {names[at]}")
            at = names.index(e["stage"])
        stage = stages[at]
        if e["role"] != ("owner" if e["kind"] == "answer" else stage["role"]):
            found.append(f"event {e['n']}: {e['role']} acts in {e['stage']}")
        if e["kind"] == "work" and not stage.get("review"):
            verdict = None
            if stage["makes"] == "answers":
                makers.add(e["by"])
        elif e["kind"] == "question":
            asked.append(e["topic"])
            if not stage["may_ask"]:
                found.append(f"event {e['n']}: a question in {e['stage']}")
        elif e["kind"] == "answer":
            answered.append(e["topic"])
            if e["topic"] not in asked:
                found.append(f"event {e['n']}: answer {e['topic']} without a question")
        elif e["kind"] == "review":
            verdict = e["result"]
            if not stage.get("review"):
                found.append(f"event {e['n']}: a review in {e['stage']}")
            if e["by"] in makers:
                found.append(f"event {e['n']}: {e['by']} reviews their own work")
        elif e["kind"] == "rework":
            if verdict != "fail":
                found.append(f"event {e['n']}: rework without a failed review")
            at, verdict = names.index(e["to"]), None
        elif e["kind"] == "handover":
            if e["to"] != (names[at + 1] if at + 1 < len(names) else None):
                found.append(f"event {e['n']}: handover to {e['to']} is not the next step")
            elif stage.get("review") and verdict != "pass":
                found.append(f"event {e['n']}: handed over without a passed review")
            at, verdict = names.index(e["to"]), None
    if sorted(asked) != sorted(answered) or len(set(asked)) != len(asked):
        found.append("questions and answers do not match one to one")
    if not makers:
        found.append("nobody implemented")
    if events[-1].get("outcome") == "delivered" and (at, verdict) != (len(names) - 1, "pass"):
        found.append("delivered without acceptance")
    if record["clock"] == "scripted" and any("person_seconds" in e for e in events):
        found.append("a scripted run claims working time of a person")
    return found


def wrong_cases(answers: dict, cases: list[dict]) -> list[dict]:
    """The oracle: an answer that is missing or written otherwise is wrong."""
    return [c for c in cases if answers.get(c["id"]) != c["expected"]]


def value(v, kind: str) -> dict:
    return {"value": None if kind == MISSING else v, "kind": kind}


def reported(v) -> dict:
    return value(v, MISSING if v is None else "reported")


def score(record: dict, v: dict, arm: dict) -> dict:
    """Status, reasons and measures of one run. What was not measured says so."""
    events, hidden = record["events"], [c for c in v["cases"] if not c["given"]]
    wrong = wrong_cases(record["answers"], v["cases"])
    outcome = events[-1].get("outcome")
    asked = {e["topic"] for e in events if e["kind"] == "question"}
    touched = {r for c in wrong for r in c["covers"]}
    reasons = event_problems(record, arm["stages"])
    if set(record["answers"]) - {c["id"] for c in v["cases"]}:
        reasons.append("answers to cases that do not exist")
    if outcome != "delivered":
        reasons.append(f"ended with {outcome}")
    if wrong:
        reasons.append(f"{len(wrong)} of {len(v['cases'])} cases wrong" + (": FALSE COMPLETION" if outcome == "delivered" else ""))
    clock = MEASURED if record["clock"] == "measured" else SIMULATED
    person = [e["person_seconds"] for e in events if "person_seconds" in e]
    count = lambda kind: value(sum(e["kind"] == kind for e in events), clock)
    return {
        "run": record["run"], "arm": record["arm"], "variant": v["name"],
        "status": "invalid" if outcome == "error" else "not accepted" if reasons else "accepted", "reasons": reasons,
        "measures": {
            "hidden cases right": value(f"{len(hidden) - sum(not c['given'] for c in wrong)} of {len(hidden)}", clock),
            "rules in failed cases": value(sorted(touched), clock),
            "open points asked": value(sorted(asked & set(OPEN)), clock),
            "open points not asked": value(sorted(set(OPEN) - asked), clock),
            "needless questions": value(len(asked - set(OPEN)), clock),
            "handovers": count("handover"), "reviews": count("review"), "rework": count("rework"),
            "cycle seconds": value(events[-1]["t"], clock),
            "waiting seconds": value(sum(e["seconds"] for e in events if e["kind"] == "wait"), clock),
            "person seconds": value(sum(person), MEASURED if person and clock == MEASURED else MISSING),
            "tokens": reported(record["tokens"]), "cost USD": reported(record["cost_usd"]),
        },
    }


def comparable(one: dict, two: dict) -> dict:
    """Measures that may be put side by side: same variant, neither invalid, and nothing from a scripted clock."""
    if one["variant"] != two["variant"] or "invalid" in (one["status"], two["status"]):
        return {}
    pairs = {m: (one["measures"][m], two["measures"][m]) for m in one["measures"]}
    return {m: (a["value"], b["value"]) for m, (a, b) in pairs.items() if not {a["kind"], b["kind"]} & {SIMULATED, MISSING}}
