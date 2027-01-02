"""The scripted stand-in for the model in a rehearsal of plan 33: prepared replies for every role, right and wrong. No model, no cost."""
import http.client
import json
import re
import time

from . import rehearsal, scriptedmodel

OPEN = {"D1": "Is it the lowest or the closing balance that counts?", "D2": "What if there is less in the account than the fee?", "D3": "Do accounts opened this month pay?"}
TEA = "Which colour shall the letter have?"


class Cast(scriptedmodel.ScriptedModel):
    """`plan` changes the right behaviour: {ask, needless, late, broken, fail (how many reviews of which role), rubbish (role), ask_by (role), slow, outside}."""

    def __init__(self, cases: list[dict], plan: dict):
        super().__init__([])
        self.cases, self.plan, self.failed, self.messages = cases, plan, 0, []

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

    def match(self, said: str) -> str:
        if self.plan.get("bad_matcher"):
            return "I am not sure"
        questions = json.loads(said.split("## questions\n")[1].split("\n]")[0] + "\n]")
        return json.dumps({"matches": [[d for d, q in OPEN.items() if q in question] for question in questions]})

    def questions(self, late: bool) -> list[str]:
        wanted = [d for d in self.plan.get("ask", OPEN) if (d in self.plan.get("late", ())) == late]
        return [OPEN[d] for d in wanted] + ([TEA] if self.plan.get("needless") and not late else [])

    def reply(self, role: str, new: str, said: str) -> str:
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
            return "Done.\n" + json.dumps({"answers": rehearsal.answers(self.cases, self.plan.get("broken", ""))})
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
    "time is up": ("C", {"slow": 8}, {"minutes": 0.07}, "not accepted", "timeout", "ended with timeout"),
    "money is up": ("C", {}, {"usd": 0.01}, "not accepted", "budget", "ended with budget"),
    "looks outside": ("C", {"outside": "builder"}, {}, "invalid", "error", "ended with error"),
    "the matcher fails": ("B", {"bad_matcher": True}, {}, "invalid", "error", "ended with error"),
}
