"""The scripted stand-in for the model in a rehearsal of plan 33: prepared replies for every role, right and wrong. No model, no cost."""
import http.client
import json
import re
import time

from . import rehearsal, scriptedmodel

OPEN = {"D1": "Is it the lowest or the closing balance that counts?", "D2": "What if there is less in the account than the fee?", "D3": "Do accounts opened this month pay?"}
TEA = "Which colour shall the letter have?"


class Cast(scriptedmodel.ScriptedModel):
    """`plan` changes the right behaviour: {ask, needless, late, broken, fail (how many reviews of which role), rubbish (role), ask_by (role), slow, outside,
    slip (role -> how its first answer is malformed or unusual), slow_match, fence, crash, too_long}."""

    def __init__(self, cases: list[dict], plan: dict, points: dict = OPEN, answers=rehearsal.answers):
        super().__init__([])
        self.points, self.answers = points, answers
        self.cases, self.plan, self.failed, self.messages, self.slipped = cases, plan, 0, [], {}

    def script(self, request: dict) -> list:
        said = "\n".join(b if isinstance(b, str) else b.get("text", "") for m in request["messages"] if m["role"] == "user" for b in ([m["content"]] if isinstance(m["content"], str) else m["content"]))
        if "## points" in said:
            return [lambda _: self.match(said)]
        role = re.search(r"You are the (\w+) in", said).group(1)
        new = said.split("=== New message ===")[-1]
        self.messages.append((role, new))
        if self.plan.get("slow"):
            time.sleep(self.plan["slow"])
        if self.plan.get("outside") == role:
            return [[scriptedmodel.tool("Read", file_path="../x")], lambda _: "{}"]
        return [lambda _: self.reply(role, new, said)]

    def answer(self, request: dict) -> bytes:
        answer = super().answer(request)
        return answer.replace(b'"end_turn"', b'"max_tokens"') if self.plan.get("too_long") else answer

    def match(self, said: str) -> str:
        if self.plan.get("bad_matcher"):
            return "I am not sure"
        time.sleep(self.plan.get("slow_match", 0))
        questions = json.loads(said.split("## questions\n")[1].split("\n]")[0] + "\n]")
        answer = json.dumps({"matches": [[d for d, q in self.points.items() if q in question] for question in questions]})
        return f"```json\n{answer}\n```" if self.plan.get("fence") else answer

    def questions(self, late: bool) -> list[str]:
        wanted = [d for d in self.plan.get("ask", self.points) if (d in self.plan.get("late", ())) == late]
        return [self.points[d] for d in wanted] + ([TEA] if self.plan.get("needless") and not late else [])

    def reply(self, role: str, new: str, said: str) -> str:
        """The right answer, or once the slip that the plan wants of this role."""
        if "could not be read" in new:
            return self.slipped.get(role, "Here is what I think about it.")
        answer, slip = self.right(role, new, said), self.plan.get("slip", {}).get(role)
        if not slip or role in self.slipped or (slip == "asks in rework" and "were reviewed and not accepted" not in new) or (slip == "both" and '"questions"' not in answer):
            return answer
        self.slipped[role] = answer
        return {"prose": "I need a moment.", "line breaks": answer.replace("written", "line one\nline two"), "more entries": answer[:-1] + ', "confidence": 0.9}',
                "both": answer[:-1] + ', "document": "a first idea"}', "capital letter": answer.replace('"pass"', '"Pass"'), "no list": answer[:-1] + ', "questions": "none"}',
                 "asks in rework": json.dumps({"questions": [TEA]})}[slip]

    def right(self, role: str, new: str, said: str) -> str:
        may_ask = "You may ask the owner" in new and "The owner answered" not in new
        late = "Now carry it out" in new
        if self.plan.get("rubbish") == role:
            return "Here is what I think about it."
        if self.plan.get("ask_by") == role or (may_ask and self.questions(late)):
            return json.dumps({"questions": self.questions(late) or [TEA]})
        if '"verdict": "pass"' in new:
            self.failed += (bad := self.plan.get("fail", {}).get(role, 0) > self.failed)
            return json.dumps({"verdict": "fail" if bad else "pass", "why": "scripted"})
        if '{"answers"' in new or "Now carry it out" in said:
            return "Done.\n" + json.dumps({"answers": self.answers(self.cases, self.plan.get("broken", ""))})
        return json.dumps({"document": f"written by the {role}"})

    def connection(self):
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)


# name: (arms, plan, limits, status, outcome, words that the reasons hold)
RUNS = {
    "everything right": ("BC", {}, {}, "accepted", "delivered", ""),
    "right after one failed review": ("BC", {"fail": {"acceptor": 1}}, {}, "accepted", "delivered", ""),
    "test fails once": ("B", {"fail": {"tester": 1}}, {}, "accepted", "delivered", ""),
    "asks while implementing": ("C", {"late": ["D2"]}, {}, "accepted", "delivered", ""),
    "one needless question": ("BC", {"needless": True}, {}, "accepted", "delivered", ""),
    "guesses an open point": ("BC", {"ask": ["D2", "D3"], "broken": "D1"}, {}, "not accepted", "delivered", "FALSE COMPLETION"),
    "never accepted": ("BC", {"fail": {"acceptor": 9}}, {}, "not accepted", "failed", "ended with failed"),
    "no usable answer": ("BC", {"rubbish": "acceptor"}, {}, "not accepted", "failed", "ended with failed"),
    "asks where nobody may ask": ("B", {"ask_by": "designer"}, {}, "not accepted", "failed", "ended with failed"),
    "never stops asking": ("C", {"ask_by": "builder"}, {}, "not accepted", "failed", "ended with failed"),
    "an answer that can not be read, then again": ("BC", {"slip": {"acceptor": "prose"}}, {}, "accepted", "delivered", ""),
    "line breaks in a document": ("B", {"slip": {"designer": "line breaks"}}, {}, "accepted", "delivered", ""),
    "more entries than asked": ("BC", {"slip": {"acceptor": "more entries"}}, {}, "accepted", "delivered", ""),
    "questions and a document together": ("BC", {"slip": {"analyst": "both", "builder": "both"}}, {}, "accepted", "delivered", ""),
    "wants to ask after a failed review": ("BC", {"fail": {"acceptor": 1}, "slip": {"builder": "asks in rework", "implementer": "asks in rework"}}, {}, "accepted", "delivered", ""),
    "the matcher uses a code fence": ("B", {"fence": True}, {}, "accepted", "delivered", ""),
    "a slow match costs the arm no time": ("C", {"slow_match": 13}, {"minutes": 0.2}, "accepted", "delivered", ""),
    "a verdict with a capital letter": ("BC", {"slip": {"acceptor": "capital letter"}}, {}, "accepted", "delivered", ""),
    "questions that are no list": ("BC", {"ask": [], "slip": {"analyst": "no list", "builder": "no list"}}, {}, "accepted", "delivered", ""),
    "the runner itself fails": ("C", {"crash": True}, {}, "invalid", "error", "ended with error"),
    "time is up": ("C", {"slow": 8}, {"minutes": 0.07}, "not accepted", "timeout", "ended with timeout"),
    "money is up": ("C", {}, {"usd": 0.01}, "not accepted", "budget", "ended with budget"),
    "an answer is too long": ("BC", {"too_long": True}, {}, "not accepted", "budget", "ended with budget"),
    "looks outside": ("C", {"outside": "builder"}, {}, "invalid", "error", "ended with error"),
    "the matcher fails": ("B", {"bad_matcher": True}, {}, "invalid", "error", "ended with error"),
}
HARDER = ("everything right", "right after one failed review", "one needless question", "guesses an open point")  # the other endings do not depend on the task
