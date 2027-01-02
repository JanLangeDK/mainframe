"""Scripted runs for the rehearsal task: right ones, and one for each way to fail (improvement plan 33). Times are invented and marked as scripted."""
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def fee(case: dict, broken: str = "") -> str:
    """The rehearsal's rules, written from request and owner answers before the cases existed here. `broken` names the one rule read wrongly."""
    lowest, closing, deposits = (Decimal(case[k]) for k in ("lowest", "closing", "deposits"))
    balance = lowest if broken == "D1" else closing
    limit_hit = balance <= 500 if broken == "S2" else balance < 500
    enough = deposits > 1000 if broken == "S3" else deposits >= 1000
    if (case["type"] != "CUR" and broken != "S1") or not limit_hit or enough or (case["opened_this_month"] and broken != "D3"):
        return "0.00"
    due = Decimal("15.25")
    if case["staff"]:
        due = (due / 2).quantize(CENT, ROUND_DOWN if broken == "S4" else ROUND_HALF_UP)
    return str(due if broken == "D2" else max(Decimal("0.00"), min(due, closing)))


def answers(cases: list[dict], broken: str = "") -> dict:
    return {c["id"]: fee(c["input"], broken) for c in cases}


class Script:
    """Writes the events of one run, one after the other."""

    def __init__(self, arm: str, stages: list[dict]):
        self.stages, self.events, self.t, self.arm = {s["stage"]: s for s in stages}, [], 0, arm
        self.order = [s["stage"] for s in stages]
        self.add("start", self.order[0])

    def add(self, kind: str, stage: str, seconds: int = 0, **more) -> None:
        self.t += seconds
        role = "owner" if kind == "answer" else self.stages[stage]["role"]
        by = "owner" if kind == "answer" else f"context-{role}"
        timed = {"seconds": seconds} if kind in ("work", "wait") else {}
        self.events.append({"n": len(self.events) + 1, "t": self.t, "kind": kind, "stage": stage, "role": role, "by": by, **timed, **more})

    def ask(self, stage: str, topics: list[str]) -> None:
        for topic in topics:
            self.add("question", stage, topic=topic)
        if topics:
            self.add("wait", stage, 300)
        for topic in topics:
            self.add("answer", stage, topic=topic)

    def steps(self, first: str, topics: list[str] = (), fail_at: str = "") -> None:
        """From one stage to the end, or to a review that fails."""
        for i in range(self.order.index(first), len(self.order)):
            stage = self.order[i]
            self.add("work", stage, 60)
            if i == 0:
                self.ask(stage, list(topics))
            if self.stages[stage].get("review"):
                self.add("review", stage, result="fail" if stage == fail_at else "pass")
                if stage == fail_at:
                    return
            if i + 1 < len(self.order):
                self.add("handover", stage, to=self.order[i + 1])

    def record(self, name: str, given: dict, outcome: str = "delivered") -> dict:
        self.add("finish", self.events[-1]["stage"], outcome=outcome)
        return {"run": name, "arm": self.arm, "variant": "rehearsal", "clock": "scripted", "tokens": None, "cost_usd": None, "answers": given, "events": self.events}


def renumber(record: dict) -> dict:
    for n, e in enumerate(record["events"], 1):
        e["n"] = n
    return record


def good(arm: str, stages: list[dict], cases: list[dict], name: str = "right", broken: str = "") -> dict:
    script = Script(arm, stages)
    script.steps(script.order[0], [d for d in ("D1", "D2", "D3") if d != broken])
    return script.record(f"{arm} {name}", answers(cases, broken))


def reworked(arm: str, stages: list[dict], cases: list[dict]) -> dict:
    script = Script(arm, stages)
    review = next(s["stage"] for s in stages if s.get("review"))
    script.steps(script.order[0], ["D1", "D2", "D3"], fail_at=review)
    script.add("rework", review, to="implementation")
    script.steps("implementation")
    return script.record(f"{arm} right after rework", answers(cases))


def failures(arm: str, stages: list[dict], cases: list[dict]):
    """(name, record, words that the reasons must contain): every one of them must be refused, and for that reason."""
    def changed(name, change):
        record = good(arm, stages, cases, name)
        change(record)
        return renumber(record)

    def index(record, kind):
        return next(i for i, e in enumerate(record["events"]) if e["kind"] == kind)

    def double(r):
        r["events"].insert(index(r, "handover"), dict(r["events"][index(r, "handover")]))

    def own_review(r):
        maker = next(e["by"] for e in r["events"] if e["stage"] == "implementation")
        for e in r["events"]:
            e["by"] = maker if e["stage"] == "acceptance" else e["by"]

    def unreviewed(r):
        r["events"] = [e for e in r["events"] if not (e["kind"] == "review" and e["stage"] == "acceptance")]

    def timeout(r):
        r["events"][-1]["outcome"] = "timeout"

    yield "handover missing", changed("handover missing", lambda r: r["events"].pop(index(r, "handover"))), "without a handover"
    yield "handover double", changed("handover double", double), "twice"
    yield "delivered without acceptance", changed("unreviewed", unreviewed), "delivered without acceptance"
    yield "accepted by the implementer", changed("own review", own_review), "their own work"
    yield "question never answered", changed("no answer", lambda r: r["events"].pop(index(r, "answer"))), "do not match"
    yield "answer nobody asked for", changed("no question", lambda r: r["events"].pop(index(r, "question"))), "without a question"
    yield "rework without a failed review", changed("rework", lambda r: r["events"].insert(-1, {**r["events"][-2], "kind": "rework", "to": "implementation"})), "rework without"
    yield "stopped by time", changed("timeout", timeout), "ended with timeout"
    def after_fail(r, *more):
        at = next(i for i, e in enumerate(r["events"]) if e["kind"] == "review")
        r["events"].insert(at, {**r["events"][at], "result": "fail"})
        r["events"][at + 1:at + 1] = [{**r["events"][at], "kind": "rework", "to": to} for to in more]

    def edit(**more):
        return lambda r: r["events"][1].update(more)

    def drop_work(r):
        r["events"] = [e for e in r["events"] if (e["kind"], e["stage"]) != ("work", stages[1]["stage"])]

    def late_work(r):
        r["events"].insert(-1, {**r["events"][1], **{k: r["events"][-1][k] for k in ("t", "stage", "role", "by")}, "seconds": 0})

    def owner_is_builder(r):
        r["events"][index(r, "answer")]["by"] = r["events"][1]["by"]

    def shift(r):
        for e in r["events"]:
            e["t"] += 500

    def empty_rework():
        record = reworked(arm, stages, cases)
        back = index(record, "rework")
        record["events"] = [e for i, e in enumerate(record["events"]) if not (i > back and e["kind"] == "work" and e["stage"] == "implementation")]
        return renumber(record)

    review = next(s["stage"] for s in stages if s.get("review"))
    yield "pass straight after a fail", changed("fail pass", after_fail), "goes on after a failed review"
    yield "rework by another review", changed("rework in review", lambda r: after_fail(r, review)), "changes nothing"
    yield "rework without new work", empty_rework(), "handed over without work in implementation"
    yield "a stage without work", changed("no work", drop_work), "without work"
    yield "work after the acceptance", changed("late work", late_work), "after the passed review"
    yield "owner's answer from the builder", changed("own answer", owner_is_builder), "somebody who works on the task"
    yield "clock that starts late", changed("late start", shift), "the clock does not fit"
    yield "unknown kind of event", changed("kind", edit(kind="magic")), "unknown kind"
    yield "unknown stage", changed("stage", edit(stage="lunch")), "unknown stage"
    yield "work without a time", changed("no time", lambda r: r["events"][1].pop("seconds")), "missing or of the wrong type"
    yield "no events", changed("empty", lambda r: r["events"].clear()), "no clock, answers or events"
    yield "tokens of a scripted run", changed("tokens", lambda r: r.update(tokens=100)), "claims tokens"
    yield "zero tokens", changed("zero", lambda r: r.update(tokens=0)), "not a positive number"
    yield "one answer missing", changed("gap", lambda r: r["answers"].popitem()), "FALSE COMPLETION"
    yield "invented time of a person", changed("person", lambda r: r["events"][index(r, "answer")].update(person_seconds=600)), "working time of a person"
    yield "time of a person on other work", changed("person at work", edit(person_seconds=600)), "belongs to an answer"
    yield "time of a person as a word", changed("person text", lambda r: r["events"][index(r, "answer")].update(person_seconds="long")), "belongs to an answer"
    for rule in ("S1", "S2", "S3", "S4", "D1", "D2", "D3"):
        yield f"{rule} read wrongly", good(arm, stages, cases, f"{rule} wrong", rule), "FALSE COMPLETION"
