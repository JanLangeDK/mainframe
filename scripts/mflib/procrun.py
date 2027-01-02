"""Carries out one run of an arm: every role is a fresh Claude Code session in the closed box, and the events get a real clock (improvement plan 33).

What a role may know is in its message, put together from the `gets` of its stage; there is no file it could read. A context that goes on (the builder of
arm C, a maker after a failed review) gets its whole earlier exchange again, word by word. Nothing that a model writes is executed.
"""
import json
import re
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path

from . import blindprobe, closedbox, process, relay

TEXTS = process.HOME / "instructions"
OTHER = "other"  # the topic of a question that the owner's sheet does not hold
NOT_DECIDED = "Not decided: follow the request."
MATCH_SECONDS = 300  # for one match; the arm gets the time back
LATE_ANSWER = 600  # as long as the relay waits for the provider: the cost of a stopped run must not be lost
ENDINGS = {"time limit": "timeout", "money limit": "budget", "turn limit": "budget"}


class Unreadable(ValueError):
    """An answer without the JSON that was asked for."""


class Ended(Exception):
    """The run is over before its last stage; the text is the outcome."""


def text(name: str, **values) -> str:
    content = (TEXTS / f"{name}.md").read_text()
    for key, value in values.items():
        content = content.replace("{" + key + "}", value)
    return content


def material(folder: Path, v: dict) -> dict:
    """What can be given to a role. Expected results exist here for the examples only."""
    shown = [{"id": c["id"], "input": c["input"], "result": c["expected"]} for c in v["cases"] if c["given"]]
    return {"request": (folder / "request.md").read_text(), "form": (folder / "form.json").read_text(), "examples": json.dumps(shown, indent=1),
            "inputs": json.dumps({c["id"]: c["input"] for c in v["cases"]}, indent=1)}


def parsed(answer: str, *names: str) -> dict:
    """The JSON object of a role with one of the expected entries. Words around it, line breaks in it and other entries are forgiven, for every role alike.
    Questions go first: who asks is not ready."""
    try:
        found = json.loads(answer[answer.find("{"):answer.rfind("}") + 1], strict=False)
    except ValueError:
        raise Unreadable from None
    asked = found.get("questions")
    if "questions" in names and asked and isinstance(asked, list) and all(isinstance(q, str) for q in asked):
        return {"questions": asked}
    if len(got := [n for n in names if n in found and n != "questions"]) != 1:
        raise Unreadable
    value = found[got[0]]
    if got[0] == "verdict":
        value = str(value).strip().lower()
    if got[0] == "verdict" and value not in ("pass", "fail") or got[0] == "answers" and not isinstance(value, dict):
        raise Unreadable
    return {got[0]: value, "why": found.get("why", "")}


def usage(folder: Path) -> dict:
    """The tokens that the provider reported, by kind."""
    total = dict.fromkeys(("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), 0)
    for path in folder.glob("*-answer.txt"):
        last = {}
        for line in path.read_text(errors="replace").splitlines():
            try:
                event = json.loads(line.removeprefix("data: ")) if line.startswith("data: {") else {}
            except ValueError:  # cut off: the relay then counts the answer as incomplete, and the cost as unavailable
                continue
            last |= {k: n for k, n in (event.get("message", event).get("usage") or {}).items() if isinstance(n, int)}
        total = {k: n + last.get(k, 0) for k, n in total.items()}
    return total


def cut_off(folder: Path, before: int) -> bool:
    """Did the last answer of this session (after the first `before` ones) end at the limit for one answer? That is a limit of the arm, no fault of the harness."""
    answers = sorted(folder.glob("*-answer.txt"))[before:]
    return bool(answers) and re.search(r'"stop_reason": ?"max_tokens"', answers[-1].read_text(errors="replace")) is not None


class Run:
    def __init__(self, arm: str, folder: Path, config: dict, place: Path, record: Path, key: str, upstream, clock: str):
        self.arm, self.stages, self.config, self.place, self.record_folder, self.clock = arm, process.arms()[arm]["stages"], config, place, record, clock
        self.v = process.variant(folder)
        self.known = material(folder, self.v) | {"owner answers": "none: nothing was asked"}
        self.events, self.talks, self.answers, self.asked, self.outside, self.sessions, self.trouble = [], {}, {}, [], [], 0, ""
        (place / "empty").mkdir()
        for name in ("arm", "matcher"):
            (record / name).mkdir()
        self.way = relay.Relay(config, key, record / "arm", closedbox.TOOLS, upstream)
        self.side = relay.Relay(config | {"limits": config["matcher_limits"]}, key, record / "matcher", closedbox.TOOLS, upstream)
        self.began = time.monotonic()

    def add(self, kind: str, stage: dict, by: str, **more) -> None:
        """`work` and `wait` last since the event before them."""
        now = 0.0 if not self.events else round(time.monotonic() - self.began, 3)
        if kind in ("work", "wait"):
            more["seconds"] = round(now - self.events[-1]["t"], 3)
        role = "owner" if kind == "answer" else stage["role"]
        self.events.append({"n": len(self.events) + 1, "t": now, "kind": kind, "stage": stage["stage"], "role": role, "by": by, **more})

    def session(self, message: str, way: relay.Relay) -> str:
        """The final text of one fresh session, or Ended."""
        self.sessions += 1
        limits, source = way.config["limits"], self.place / "empty"
        stopped, before, options = False, way.count, ["--effort", self.config["effort"], "--max-budget-usd", str(limits["usd"])]
        try:
            output = closedbox.session(source, self.place / f"home-{self.sessions}", way.port, message, self.config["model"], max(1, int(way.deadline - time.monotonic())), options=options).stdout
        except subprocess.TimeoutExpired as e:
            stopped, output = True, (e.stdout or b"").decode(errors="replace")
        (self.record_folder / f"session-{self.sessions}.jsonl").write_text(output)
        if outside := blindprobe.review(output, source):
            self.outside += outside
            raise Ended("error")
        if stopped:
            raise Ended("timeout")
        end = next((e for e in blindprobe.events(output) if e.get("type") == "result"), {})
        if end.get("subtype") == "success" and not end.get("is_error"):
            return end["result"]
        raise Ended("budget" if end.get("subtype") == "error_max_budget_usd" or cut_off(way.record, before) else ENDINGS.get((way.refused or [""])[-1], "error"))

    def say(self, by: str, message: str, stage: dict) -> str:
        """One more message in a context; its earlier exchange goes with it."""
        talk = self.talks.setdefault(by, [])
        before = "".join(f"=== Earlier message to you ===\n{m}\n\n=== Your answer ===\n{a}\n\n" for m, a in talk)
        answer = self.session(before + ("=== New message ===\n" if talk else "") + message, self.way)
        talk.append((message, answer))
        self.add("work", stage, by)
        return answer

    def match(self, questions: list[str]) -> list[list[str]]:
        """Which points of the owner's sheet each question asks about. This session knows neither the arm nor its work, and not the owner's answers."""
        points = {d: p["question"] for d, p in self.v["open"].items()}
        message = f"{text('matcher')}\n## points\n{json.dumps(points, indent=1)}\n\n## questions\n{json.dumps(questions, indent=1)}\n"
        for _ in range(2):  # a second session when the first answer can not be used, like every role
            self.side.deadline = time.monotonic() + MATCH_SECONDS
            try:
                found = parsed(self.session(message, self.side), "matches")["matches"]
                if len(found) == len(questions) and all(set(m) <= set(points) for m in found):
                    return [sorted(set(m)) or [OTHER] for m in found]
            except (Unreadable, TypeError):
                continue
            except Ended:
                break
        raise Ended("error")  # the harness failed, not the arm

    def ask(self, questions: list, stage: dict, by: str) -> str:
        """Questions and the owner's prepared answers as events; returns the answers as a message."""
        asked_at, began = self.events[-1]["t"], time.monotonic()
        matches = self.match(questions)
        self.way.deadline += time.monotonic() - began  # waiting for the harness costs the arm no time
        topics = [t for m in matches for t in m]
        for topic in topics:
            self.add("question", stage, by, topic=topic)
            self.events[-1]["t"] = asked_at  # its topic is known only after the match
        self.add("wait", stage, by)
        for topic in topics:
            self.add("answer", stage, "owner", topic=topic)
        said = [(q, " ".join(self.v["open"][t]["answer"] if t != OTHER else NOT_DECIDED for t in m)) for q, m in zip(questions, matches)]
        self.asked += [{"stage": stage["stage"], "question": q, "topics": m} for q, m in zip(questions, matches)]
        pairs = "\n".join(f"Question: {q}\nThe owner: {a}" for q, a in said)
        self.known["owner answers"] = pairs if self.known["owner answers"].startswith("none") else f"{self.known['owner answers']}\n{pairs}"
        return f"The owner answered:\n\n{pairs}\n"

    def hear(self, by: str, message: str, stage: dict, *wanted: str) -> dict:
        """The reply of a role. What can not be read may be repeated once, in every role."""
        try:
            return parsed(self.say(by, message, stage), *wanted)
        except Unreadable:
            try:
                return parsed(self.say(by, text("repeat", wanted=", ".join(wanted)), stage), *wanted)
            except Unreadable:
                raise Ended("failed") from None

    def given(self, names: list[str]) -> str:
        return "".join(f"\n## {n}\n{self.known[n]}\n" for n in names)

    def asking(self, rounds: int) -> str:
        return text("asking", rounds=str(rounds)) if rounds else text("asked-out")

    def make(self, stage: dict, by: str) -> dict:
        """A stage that makes something, with its questions."""
        rounds, wanted = self.config["question_rounds"] if stage["may_ask"] else 0, "answers" if stage["makes"] == "answers" else "document"
        begin = "" if "continues" in stage else text("common", role=stage["role"])
        message = begin + text(stage["instruction"], asking=self.asking(rounds)) + self.given(stage["gets"])
        while "questions" in (reply := self.hear(by, message, stage, wanted, *(["questions"] if rounds else []))):
            rounds -= 1
            message = f"{self.ask(reply['questions'], stage, by)}\n{self.asking(rounds)}\nOtherwise go on with the same step and answer as described."
        return reply

    def keep(self, stage: dict, reply: dict) -> None:
        if stage["makes"] == "answers":
            self.answers = reply["answers"]
            self.known["answers"] = json.dumps(self.answers, indent=1)
        else:
            self.known[stage["makes"]] = str(reply["document"])

    def review(self, stage: dict, by: str) -> bool:
        reply = self.hear(by, text("common", role=stage["role"]) + text(stage["instruction"]) + self.given(stage["gets"]), stage, "verdict")
        self.known["review"] = str(reply.get("why", ""))
        self.add("review", stage, by, result=reply["verdict"])
        return reply["verdict"] == "pass"

    def follow(self) -> str:
        """Through the stages to the outcome. A failed review goes back to the implementation, at most twice."""
        names, at, returns = [s["stage"] for s in self.stages], 0, 0
        maker = names.index("implementation")
        while True:
            stage = self.stages[at]
            by = f"{stage['role']}-{returns + 1}" if stage.get("review") else f"{stage['role']}-1"
            if stage.get("review"):
                if not self.review(stage, by):
                    if returns == process.REWORK_LIMIT:
                        return "failed"
                    returns += 1
                    self.add("rework", stage, by, to="implementation")
                    at, stage = maker, self.stages[maker]
                    by = f"{stage['role']}-1"
                    self.keep(stage, self.hear(by, text("rework") + self.given(["review"]), stage, "answers"))
            else:
                self.keep(stage, self.make(stage, by))
            if at + 1 == len(names):
                return "delivered"
            self.add("handover", stage, by, to=names[at + 1])
            at += 1

    def go(self, name: str) -> dict:
        """The record that the scorer reads, and beside it what only the evaluator needs."""
        self.add("start", self.stages[0], f"{self.stages[0]['role']}-1")
        with ExitStack() as open_:
            open_.enter_context(self.way)
            open_.enter_context(self.side)
            try:
                outcome = self.follow()
            except Ended as e:
                outcome = str(e)
            except Exception as e:  # a fault of the runner must not cost the runs that follow in a paid block
                outcome, self.trouble = "error", repr(e)
            for way in (self.way, self.side):
                way.lock.acquire(timeout=LATE_ANSWER)  # an answer that is still on its way
        last = self.events[-1]
        self.add("finish", next(s for s in self.stages if s["stage"] == (last["to"] if last["kind"] in ("handover", "rework") else last["stage"])), last["by"] if last["by"] != "owner" else f"{self.stages[0]['role']}-1", outcome=outcome)
        real = self.clock == "measured"
        complete = not self.way.estimated
        record = {"run": name, "arm": self.arm, "variant": self.v["name"], "clock": self.clock, "answers": self.answers, "events": self.events,
                  "tokens": (sum(usage(self.record_folder / "arm").values()) or None) if real and complete else None, "cost_usd": (round(self.way.spent, 4) or None) if real and complete else None}
        beside = {"asked": self.asked, "matches_read_by_a_person": False, "tokens": usage(self.record_folder / "arm"), "trouble": self.trouble, "outside": self.outside, "sessions": self.sessions, "refused": self.way.refused + self.side.refused, "arm_usd_at_most": round(self.way.spent, 4), "matcher_usd_at_most": round(self.side.spent, 4)}
        for file, content in (("record", record), ("beside", beside)):
            (self.record_folder / f"{file}.json").write_text(json.dumps(content, indent=1) + "\n")
        return record
