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
SHAPES = {"rehearsal": (4, 3, 20, 14), "harder": (8, 5, 30, 22)}  # stated rules, open points, cases, hidden cases
MEASURED, SIMULATED, MISSING = "measured", "simulated", "unavailable"


def arms() -> dict:
    return json.loads((HOME / "treatments.json").read_text())["arms"]


def variant(folder) -> dict:
    owner, cases, misread = (json.loads((folder / f"{n}.json").read_text()) for n in ("owner", "cases", "misread"))
    return {"name": owner["variant"], "open": owner["open"], "stated": owner["stated"], "cases": cases["cases"], "misread": misread}


def checksums() -> dict:
    own = [*HOME.glob("*"), *(HOME / "rehearsal").glob("*"), *(HOME / "harder").glob("*"), *(HOME / "instructions").glob("*")]  # the other folders belong to later plans, with checksums of their own
    files = [p for p in sorted(own) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    files += [config.REPO / f"scripts/mflib/{n}.py" for n in ("process", "procrun", "closedbox", "relay", "blindprobe", "harder")]  # scoring, runner and its walls
    files.append(config.REPO / "scripts/process.py")
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def rules(v: dict) -> tuple[list[str], list[str]]:
    return sorted(v["stated"]), sorted(v["open"])


def profile_problems(v: dict, shape: str = "rehearsal") -> list[str]:
    """Is the variant built like the others of its shape? Same number of rules, open points, cases and examples."""
    (stated, points, total, unseen), cases, found = SHAPES[shape], v["cases"], []
    stated_rules, open_points = [f"S{n + 1}" for n in range(stated)], [f"D{n + 1}" for n in range(points)]
    hidden = [c for c in cases if not c["given"]]
    if (sorted(v["stated"]), sorted(v["open"])) != (stated_rules, open_points):
        return [f"not {stated} stated rules and {points} open points"]
    if (len(cases), len(hidden), len({c["id"] for c in cases})) != (total, unseen, total):
        found.append(f"not {total} cases with {unseen} hidden")
    if any(set(c["covers"]) & set(open_points) for c in cases if c["given"]):
        found.append("an example shows an open point")
    found += [f"{r}: fewer than 2 cases" for r in stated_rules if sum(r in c["covers"] for c in cases) < 2]
    found += [f"{d}: fewer than 3 hidden cases" for d in open_points if sum(d in c["covers"] for c in hidden) < 3]
    if any(c["covers"] != [r for r in stated_rules + open_points if v["misread"][r][c["id"]] != c["expected"]] for c in cases):
        found.append("a case does not name exactly the rules that decide it")
    if any(rules != [r] for r in stated_rules + open_points for rules in [broken_rules(v["misread"][r], v)]):
        found.append("two misread rules can not be stated_rules apart")
    if len({json.dumps(c["input"], sort_keys=True) for c in cases}) != len(cases):
        found.append("the same input twice")
    return found


NUMBER = (int, float)
EXTRA = {"start": {}, "work": {"seconds": NUMBER}, "wait": {"seconds": NUMBER}, "question": {"topic": str}, "answer": {"topic": str},
         "handover": {"to": str}, "rework": {"to": str}, "review": {"result": str}, "finish": {"outcome": str}}
WORDS = {"result": ("pass", "fail"), "outcome": ("delivered", "failed", "timeout", "budget", "error"), "clock": ("scripted", "measured")}
REWORK_LIMIT = 2


def schema_problems(record: dict, names: list[str]) -> list[str]:
    """Is it a record at all? Nothing else is looked at while this finds something."""
    if record.get("clock") not in WORDS["clock"] or not isinstance(record.get("answers"), dict) or not record.get("events"):
        return ["no clock, answers or events"]
    found = []
    for i, e in enumerate(record["events"], 1):
        wanted = {"n": int, "t": NUMBER, "stage": str, "role": str, "by": str, **EXTRA.get(e.get("kind"), {})}
        if e.get("kind") not in EXTRA:
            found.append(f"event {i}: unknown kind {e.get('kind')}")
        elif any(not isinstance(e.get(k), kind) for k, kind in wanted.items()):
            found.append(f"event {i}: a field is missing or of the wrong type")
        elif e["stage"] not in names or ("to" in e and e["to"] not in names) or any(e[k] not in w for k, w in WORDS.items() if k in e):
            found.append(f"event {i}: unknown stage or word")
        elif "person_seconds" in e and (e["kind"] != "answer" or not isinstance(e["person_seconds"], NUMBER)):
            found.append(f"event {i}: time of a person belongs to an answer of the owner, as a number")
        elif min(e["t"], e.get("seconds", 0), e.get("person_seconds", 0)) < 0:
            found.append(f"event {i}: negative time")
    for name in ("tokens", "cost_usd"):
        if record.get(name) is not None and (not isinstance(record[name], NUMBER) or record[name] <= 0):
            found.append(f"{name} is not a positive number")
    return found


def frame_problems(record: dict) -> list[str]:
    """Numbers, clock, people: what can be seen without following the stages."""
    events, found = record["events"], []
    if [e["n"] for e in events] != list(range(1, len(events) + 1)):
        found.append("events missing or double")
    if events[0]["t"] != 0 or any(b["t"] - a["t"] < b.get("seconds", 0) - 0.001 for a, b in zip(events, events[1:])):
        found.append("the clock does not fit the events")
    if [e["n"] for e in events if e["kind"] == "start"] != [1] or [e["n"] for e in events if e["kind"] == "finish"] != [len(events)]:
        found.append("not one start at the beginning and one finish at the end")
    if {e["by"] for e in events if e["kind"] == "answer"} & {e["by"] for e in events if e["kind"] != "answer"}:
        found.append("the owner's answer comes from somebody who works on the task")
    if sum(e["kind"] == "rework" for e in events) > REWORK_LIMIT:
        found.append(f"more than {REWORK_LIMIT} returns")
    claims = [name for name in ("tokens", "cost_usd") if record.get(name) is not None] + ["working time of a person"] * any("person_seconds" in e for e in events)
    if record["clock"] == "scripted" and claims:
        found.append(f"a scripted run claims {', '.join(claims)}")
    return found


def event_problems(record: dict, stages: list[dict]) -> list[str]:
    """Follows the events through the stages and says where the way of working was not kept."""
    names, found = [s["stage"] for s in stages], []
    at, verdict, worked, makers, asked, answered = 0, None, False, set(), [], []

    def wrong(event, text):
        found.append(f"event {event['n']}: {text}")

    for e in record["events"]:
        kind = e["kind"]
        if kind == "handover" and names.index(e["stage"]) < at:
            wrong(e, f"handover from {e['stage']} twice")
            continue
        if e["stage"] != names[at]:
            wrong(e, f"in {e['stage']} without a handover from {names[at]}")
            at, verdict, worked = names.index(e["stage"]), None, False
        stage = stages[at]
        if e["role"] != ("owner" if kind == "answer" else stage["role"]):
            wrong(e, f"{e['role']} acts in {e['stage']}")
        if verdict == "fail" and kind not in ("wait", "rework", "finish"):
            wrong(e, "goes on after a failed review")
        if verdict == "pass" and kind not in ("wait", "handover", "finish"):
            wrong(e, "something after the passed review")
        if kind == "work":
            worked = True
            if stage["makes"] == "answers":
                makers.add(e["by"])
        elif kind == "question":
            asked.append(e["topic"])
            if not stage["may_ask"]:
                wrong(e, f"a question in {e['stage']}")
        elif kind == "answer":
            answered.append(e["topic"])
            if answered.count(e["topic"]) > asked.count(e["topic"]):
                wrong(e, f"answer {e['topic']} without a question")
        elif kind == "review":
            verdict = e["result"]
            if not stage.get("review"):
                wrong(e, f"a review in {e['stage']}")
            if not worked:
                wrong(e, "a review without work")
            if e["by"] in makers:
                wrong(e, f"{e['by']} reviews their own work")
        elif kind == "rework":
            back = names.index(e["to"])
            if verdict != "fail":
                wrong(e, "rework without a failed review")
            if back >= at or stages[back].get("review"):
                wrong(e, f"rework in {e['to']} changes nothing")
            at, verdict, worked = back, None, False
        elif kind == "handover":
            if at + 1 == len(names) or e["to"] != names[at + 1]:
                wrong(e, f"handover to {e['to']} is not the next step")
            if not worked:
                wrong(e, f"handed over without work in {e['stage']}")
            if stage.get("review") and verdict != "pass":
                wrong(e, "handed over without a passed review")
            at, verdict, worked = names.index(e["to"]), None, False
    if sorted(asked) != sorted(answered):
        found.append("questions and answers do not match one to one")
    if record["events"][-1].get("outcome") == "delivered" and (at, verdict) != (len(names) - 1, "pass"):
        found.append("delivered without acceptance")
    if record["events"][-1].get("outcome") == "delivered" and not makers:
        found.append("nobody implemented")
    return found


def wrong_cases(answers: dict, cases: list[dict]) -> list[dict]:
    """The oracle: an answer that is missing or written otherwise is wrong."""
    return [c for c in cases if answers.get(c["id"]) != c["expected"]]


def value(v, kind: str) -> dict:
    return {"value": None if kind == MISSING else v, "kind": kind}


def broken_rules(answers: dict, v: dict) -> list[str]:
    """Rules read wrongly in the one way that `misread` foresees: every case that depends on the rule has exactly that result.
    Two rules broken together can hide each other; the failed cases are always listed too."""
    decides = {r: {c["id"] for c in v["cases"] if r in c["covers"]} for r in sum(rules(v), [])}
    named = [r for r in decides if all(answers.get(c) == v["misread"][r][c] for c in decides[r])]
    return [r for r in named if not any(decides[r] < decides[s] for s in named)]  # the wider rule explains these cases already


def person_time(events: list[dict]) -> dict:
    """Only complete times count: every answer of the owner has to be timed."""
    answers = [e for e in events if e["kind"] == "answer"]
    timed = [e["person_seconds"] for e in events if "person_seconds" in e]
    complete = answers and len(timed) == len(answers)
    return value(sum(timed), MEASURED if complete else MISSING)


def measures(record: dict, v: dict, wrong: list[dict], kept: bool) -> dict:
    """`kept`: the run ended by itself and followed its way of working; otherwise it counts 0 in the decision."""
    events, hidden = record["events"], [c for c in v["cases"] if not c["given"]]
    clock = MEASURED if record["clock"] == "measured" else SIMULATED
    topics = [e["topic"] for e in events if e["kind"] == "question"]
    asked = set(topics) & set(v["open"])

    def seen(content):
        return value(content, clock)

    def count(kind):
        return seen(sum(e["kind"] == kind for e in events))

    def reported(name):
        return value(record.get(name), MISSING if record.get(name) is None else "reported")

    return {
        "hidden cases right": seen(f"{len(hidden) - sum(not c['given'] for c in wrong)} of {len(hidden)}"),
        "counts for H1": seen(len(hidden) - sum(not c["given"] for c in wrong) if kept else 0),
        "failed cases": seen([c["id"] for c in wrong]), "rules broken": seen(broken_rules(record["answers"], v)),
        "open points asked": seen(sorted(asked)), "open points not asked": seen(sorted(set(v["open"]) - asked)),
        "needless questions": seen(len(topics) - len(asked)),
        "handovers": count("handover"), "reviews": count("review"), "rework": count("rework"),
        "cycle seconds": seen(events[-1]["t"]), "waiting seconds": seen(sum(e["seconds"] for e in events if e["kind"] == "wait")),
        "person seconds": person_time(events), "tokens": reported("tokens"), "cost USD": reported("cost_usd"),
    }


def score(record: dict, v: dict, arm: dict) -> dict:
    """Status, reasons and measures of one run. What was not measured says so."""
    result = {"run": record.get("run"), "arm": record.get("arm"), "variant": v["name"], "clock": record.get("clock"), "measures": {}}
    broken = schema_problems(record, [s["stage"] for s in arm["stages"]])
    if broken:
        ended = (record.get("events") or [{}])[-1].get("outcome")
        return {**result, "status": "invalid" if ended == "error" else "not accepted", "reasons": broken, "measures": {"counts for H1": value(0, MEASURED if record.get("clock") == "measured" else SIMULATED)}}
    outcome, wrong = record["events"][-1].get("outcome"), wrong_cases(record["answers"], v["cases"])
    reasons = frame_problems(record) + event_problems(record, arm["stages"])
    if record.get("variant") != v["name"]:
        reasons.append("the record belongs to another variant")
    if set(record["answers"]) - {c["id"] for c in v["cases"]}:
        reasons.append("answers to cases that do not exist")
    kept = not reasons and outcome in ("delivered", "failed")
    if outcome != "delivered":
        reasons.append(f"ended with {outcome}")
    if wrong:
        reasons.append(f"{len(wrong)} of {len(v['cases'])} cases wrong" + (": FALSE COMPLETION" if outcome == "delivered" else ""))
    status = "invalid" if outcome == "error" else "not accepted" if reasons else "accepted"
    return {**result, "status": status, "reasons": reasons, "measures": measures(record, v, wrong, kept)}


def comparable(one: dict, two: dict) -> dict:
    """Measures that may be put side by side: same variant, both with a real clock, neither invalid, nothing missing."""
    if one["variant"] != two["variant"] or "invalid" in (one["status"], two["status"]) or {one["clock"], two["clock"]} != {"measured"}:
        return {}
    both = one["measures"].keys() & two["measures"].keys()
    return {m: (one["measures"][m]["value"], two["measures"][m]["value"]) for m in sorted(both) if MISSING not in (one["measures"][m]["kind"], two["measures"][m]["kind"])}
