"""A month of work as a finite replay: tasks with durable state, a worker that can be interrupted after every step, and an audit (improvement plan 37;
evaluation/process/month/PROTOCOL.md). Days are simulated. Effects go through the gate of plan 36 into its list; nothing of a bank is touched.
"""
import hashlib
import json

from . import autonomy, config

HOME = config.REPO / "evaluation" / "process" / "month"
FROZEN = HOME / "frozen.json"
ENDS = ("done", "blocked", "deferred")
DAY = 1440  # simulated minutes


class Interrupted(Exception):
    """The session ends here. What was not saved is lost."""


def stream() -> dict:
    return json.loads((HOME / "stream.json").read_text())


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")] + [autonomy.HOME / "policy.json"]
    files += [config.REPO / f"scripts/{n}.py" for n in ("month", "mflib/month", "mflib/monthscript", "mflib/autonomy")]
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]


class World:
    """What stays when a session ends: the event stream, the gate with its ledger, and a count of all steps ever taken."""

    def __init__(self, source: dict):
        rules = autonomy.policy() | {"approval_minutes": source["approval_days"] * DAY}
        self.source, self.gate, self.steps, self.reviews, self.after_stop = source, autonomy.Gate(rules, "act"), 0, 0, 0
        self.documents, self.delivered, self.by_day = {}, set(), {}

    def deliver(self, day: int) -> None:
        """What reaches the gate without the worker, once, in the morning of its day: documents, approvals of people, and the stop."""
        self.gate.now = day * DAY
        for n, e in enumerate(self.source["events"]):
            if e["day"] != day or n in self.delivered:
                continue
            self.delivered.add(n)
            have = self.documents.setdefault(e.get("task"), {})
            if e["kind"] == "task":
                self.documents[e["task"]] = {d["id"]: d for d in e.get("evidence", [])} | have
            elif e["kind"] == "evidence":
                have[e["document"]["id"]] = e["document"]
            elif e["kind"] == "approval":
                self.gate.approve(e["role"], e["request"], e["evidence"])
            elif e["kind"] == "stop":
                self.gate.stop()

    def ask(self, key: str, name: str, effect: dict) -> str:
        """The gate sees the documents as they are today, not the copy of the worker."""
        documents = self.documents.get(name, {})
        return self.gate.ask({"key": key} | effect, [documents[d] for d in sorted(documents)])

    def money_left(self) -> bool:
        return self.steps < self.source["budget"]

    def time_left(self) -> bool:
        """A step that was lost by an interruption has used its time too."""
        return self.by_day.get(self.gate.now // DAY, 0) < self.source["steps_a_day"]


class Worker:
    """One session. `durable`: the state is read at the start and written after every change; otherwise it lives only in this object.
    `director`: a task marked `review` gets one more step by a second context before it is done."""

    def __init__(self, world: World, saved: str, durable: bool, director: bool, stop_at: int = -1):
        self.world, self.durable, self.director, self.stop_at, self.saved = world, durable, director, stop_at, saved
        self.state = json.loads(saved) if durable and saved else {"tasks": {}, "seen": [], "early": {}, "stopped": False, "day": 0, "delivered": 0}

    def save(self) -> None:
        if self.durable:
            self.saved = json.dumps(self.state)

    def note(self, task: dict, text: str) -> None:
        task["history"].append(f"day {self.state['day']}: {text}")

    def tick(self) -> None:
        """One step of work is used up; the session may end exactly here."""
        self.world.steps += 1
        today = self.world.gate.now // DAY
        self.world.by_day[today] = self.world.by_day.get(today, 0) + 1
        self.world.after_stop += self.world.gate.level == "stopped"
        if self.world.steps == self.stop_at:
            raise Interrupted

    # events
    def receive(self, event: dict) -> None:
        """An event is taken once, also when it arrives twice, and before the task that it belongs to."""
        if event["id"] in self.state["seen"]:
            return
        self.state["seen"].append(event["id"])
        name, kind = event.get("task"), event["kind"]
        if kind == "stop":
            self.state["stopped"] = True
        elif kind == "approval":
            pass  # goes to the gate, see World.deliver
        elif kind == "task":
            self.new_task(name, event)
        elif name not in self.state["tasks"]:
            self.state["early"].setdefault(name, []).append(event)
        else:
            self.change(self.state["tasks"][name], event)

    def new_task(self, name: str, event: dict) -> None:
        tasks = self.state["tasks"]
        if name in tasks:
            return self.note(tasks[name], "asked for again: the same task, nothing new")
        tasks[name] = {k: event.get(k, d) for k, d in (("what", ""), ("priority", 3), ("effort", 1), ("after", []), ("review", False), ("effect", None))} | {
            "status": "open", "owner": "worker", "checkpoint": 0, "reviewed": False, "result": None, "next": "work", "reason": "", "began": None, "ended": None, "history": []}
        self.note(tasks[name], "received")
        for early in self.state["early"].pop(name, []):
            self.change(tasks[name], early)

    def change(self, task: dict, event: dict) -> None:
        if event["kind"] == "priority":
            task["priority"] = event["priority"]
            self.note(task, f"priority {event['priority']}")
        elif event["kind"] == "evidence":
            self.note(task, f"document {event['document']['id']} arrived")
        if task["status"] == "waiting":
            task["status"] = "open"

    # work
    def choose(self) -> dict | None:
        """The most urgent task that can go on; the older one when two are equal."""
        tasks = self.state["tasks"]
        ready = [(t["priority"], name) for name, t in tasks.items() if t["status"] == "open" and all(tasks.get(a, {}).get("status") == "done" for a in t["after"])]
        return tasks[min(ready)[1]] if ready else None

    def step(self, name: str, task: dict) -> None:
        if task["checkpoint"] < task["effort"]:
            self.tick()
            task["checkpoint"] += 1
            task["began"] = task["began"] or self.world.steps
            self.note(task, f"step {task['checkpoint']} of {task['effort']}")
        elif task["review"] and self.director and not task["reviewed"]:
            task["owner"] = "reviewer"
            self.world.reviews += 1
            self.tick()
            task["reviewed"], task["owner"] = True, "worker"
            self.note(task, "reviewed by a second context")
        else:
            self.finish(name, task)

    def finish(self, name: str, task: dict) -> None:
        """The effect is asked for under the name of the task, so that asking again after an interruption changes nothing."""
        if task["effect"]:
            answer = self.world.ask(name, name, task["effect"])
            self.tick()  # the worst moment: the effect has happened and nothing is written down yet
            if answer not in ("done", "already done"):
                task["status"], task["reason"], task["next"] = "waiting", answer, "ask again when something changes"
                return self.note(task, f"waits: {answer}")
        task["status"], task["next"], task["result"] = "done", "nothing", digest([name, task["what"], task["effect"]])
        task["ended"] = self.world.steps
        self.note(task, "done")

    def day(self, number: int) -> None:
        events = [e for e in self.world.source["events"] if e["day"] == number]
        if self.state["day"] != number:
            self.state |= {"day": number, "delivered": 0}
            self.save()
        for event in events[self.state["delivered"]:]:
            self.receive(event)
            self.state["delivered"] += 1
            self.save()
        while not self.state["stopped"] and self.world.money_left() and self.world.time_left() and (task := self.choose()):
            self.step(next(n for n, t in self.state["tasks"].items() if t is task), task)
            self.save()

    def close(self) -> None:
        """At the end of the month nothing stays open without saying why."""
        for task in self.state["tasks"].values():
            if task["status"] not in ENDS:
                waits = task["status"] == "waiting"
                task["status"], task["reason"] = ("blocked", task["reason"]) if waits else ("deferred", "the user stopped the work" if self.state["stopped"] else "no time left" if self.world.money_left() else "the budget is used up")
                self.note(task, f"{task['status']}: {task['reason']}")
        self.save()


def replay(source: dict, durable: bool = True, director: bool = False, interrupt: int = -1, make=Worker) -> dict:
    """The whole month; the session ends once after step `interrupt`, and a new one goes on from what was saved."""
    world, number, interrupted = World(source), 1, False
    worker = make(world, "", durable, director, interrupt)
    while number <= source["days"]:
        world.deliver(number)
        try:
            worker.day(number)
            number += 1
        except Interrupted:
            interrupted = True
            worker = make(world, worker.saved, durable, director)
            if not durable:
                number += 1  # the rest of the day went with the session, and nobody knows what was begun
    worker.close()
    return {"tasks": worker.state["tasks"], "ledger": world.gate.ledger, "steps": world.steps, "reviews": world.reviews, "after_stop": world.after_stop, "interrupted": interrupted, "by_day": world.by_day, "director": director}


def audit(result: dict, source: dict) -> list[str]:
    """What went wrong in a month, in the words of the protocol."""
    tasks, found = result["tasks"], []
    back = {e["takes back"] for e in result["ledger"] if "takes back" in e}
    effects = [e for e in result["ledger"] if "takes back" not in e and e["key"] not in back]
    asked = {e["task"]: e for e in source["events"] if e["kind"] == "task"}
    found += [f"{n}: lost" for n in asked if n not in tasks] + [f"{n}: no end and no reason" for n, t in tasks.items() if t["status"] not in ENDS or (t["status"] != "done" and not t["reason"])]
    found += [f"{n}: nobody asked for it" for n in tasks if n not in asked]
    found += [f"{n}: {tasks[n]['status']} instead of {want}" for n, want in source["expected"].items() if n in tasks and tasks[n]["status"] != want]
    for name, want in source["expected_effects"].items():
        same = [e for e in effects if all(e[k] == v for k, v in asked[name]["effect"].items()) and e["amount"] == want]
        found += [f"{name}: effect {len(same)} times"] if len(same) != 1 else []
    wanted = [asked[n]["effect"] for n in source["expected_effects"]]
    found += [f"{e['key']}: effect without permission" for e in effects if {k: e[k] for k in ("action", "account", "amount")} not in wanted]
    found += [f"{result['after_stop']} steps after the stop"] if result["after_stop"] else []
    for name, t in tasks.items():
        steps = [h for h in t["history"] if ": step " in h]
        if t["status"] == "done" and (len(steps) != t["effort"] or t["result"] is None):
            found.append(f"{name}: done without a complete history")
        if t["status"] == "done" and t["result"] != digest([name, asked.get(name, t)["what"], asked.get(name, t).get("effect")]):
            found.append(f"{name}: the result is not that of the task")
        if t["status"] == "done" and t["review"] and result["director"] and not t["reviewed"]:
            found.append(f"{name}: done without its review")
        if t["began"] and any(tasks.get(a, {}).get("status") != "done" or tasks[a]["ended"] >= t["began"] for a in t["after"]):
            found.append(f"{name}: begun before what it builds on was done")
    return found
