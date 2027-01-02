"""One controlled improvement: proposed from used cases, judged on fresh ones by somebody else, put in use by the owner, and taken back (improvement plan 40;
evaluation/process/improvement/PROTOCOL.md). Nothing here changes an installed skill or a program of a bank.
"""
import copy
import hashlib
import json

from . import config, skills

HOME = config.REPO / "evaluation" / "process" / "improvement"
FROZEN = HOME / "frozen.json"
OPEN, JUDGED, ACTIVE, REJECTED, ENDED = "proposed", "judged", "in use", "rejected", "replaced"


class Refused(Exception):
    pass


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    files += [config.REPO / f"scripts/{n}.py" for n in ("improvement", "mflib/improvement", "mflib/improvementscript")]
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def rules() -> dict:
    return json.loads((HOME / "rules.json").read_text())


def judge_digest(book: dict) -> str:
    """Everything that decides about right and wrong: scorer, this file, standard, both case sets with their keys, and the rules in use."""
    files = [config.REPO / "scripts/mflib/skills.py", config.REPO / "scripts/mflib/improvement.py", skills.HOME / "standard.json", *(HOME / s / f for s in ("used", "fresh") for f in ("units.json", "key.json"))]
    return hashlib.sha256(b"".join(p.read_bytes() for p in files) + json.dumps(book, sort_keys=True).encode()).hexdigest()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Cycle:
    """The versions of one skill with their texts, the case sets, and a history of who did or tried what. A version is never changed or deleted, only its status.
    `save` writes all of it down, `resume` goes on from there."""

    def __init__(self, book: dict, text: str):
        self.state = {"book": book, "judge": judge_digest(book), "sets": {"used": "used", "fresh": "fresh"}, "history": [],
                      "versions": [{"version": 1, "text": text, "sha256": sha(text), "replaces": None, "status": ACTIVE, "by": book["owner"]}]}

    @classmethod
    def resume(cls, saved: str) -> "Cycle":
        cycle = cls.__new__(cls)
        cycle.state = json.loads(saved)
        return cycle

    def save(self) -> str:
        return json.dumps(self.state)

    def note(self, role: str, what: str) -> None:
        self.state["history"].append(f"{role}: {what}")

    def need(self, condition: bool, role: str, reason: str) -> None:
        """What is refused is written down too."""
        if not condition:
            self.note(role, f"refused: {reason}")
            raise Refused(reason)

    def _find(self, number: int) -> dict:
        found = [v for v in self.state["versions"] if v["version"] == number]
        self.need(bool(found), "anybody", f"there is no version {number}")
        return found[0]

    def _active(self) -> dict:
        return next(v for v in self.state["versions"] if v["status"] == ACTIVE)

    def version(self, number: int) -> dict:
        """A copy: changing it changes nothing here."""
        return copy.deepcopy(self._find(number))

    @property
    def active(self) -> int:
        return self._active()["version"]

    @property
    def history(self) -> list[str]:
        return list(self.state["history"])

    def read(self, role: str, name: str) -> tuple[list[dict], dict]:
        """Cases by role. The fresh ones are for the curator alone, and every look at them is written down; the judge gets them only inside `evaluate`."""
        status = self.state["sets"].get(name)
        self.need(name in self.state["book"]["roles"].get(role, []) or status == "used" and role in self.state["book"]["roles"], role, f"may not read the {name} cases")
        if status != "used":
            self.note(role, f"reads the {name} cases")
        return skills.load(HOME / name)

    def propose(self, role: str, version: int, text: str, changes: list[str], evidence: list[str]) -> None:
        """A new version with one change, and the used cases that gave the reason."""
        self.need(role == "proposer", role, "only the proposer proposes: everybody else may see fresh cases")
        self.need(len(changes) == self.state["book"]["changes_per_proposal"], role, "one change at a time, or nobody knows what helped")
        known, _ = self.read(role, "used")
        self.need(bool(evidence) and set(evidence) <= {u["id"] for u in known}, role, "the reason must lie in used cases")
        self.need(all(v["version"] != version for v in self.state["versions"]), role, "a version is never overwritten")
        self.need(bool(text.strip()) and all(v["text"] != text for v in self.state["versions"]), role, "no new text")
        self.state["versions"].append({"version": version, "text": text, "sha256": sha(text), "changes": changes, "evidence": evidence, "status": OPEN, "by": role, "replaces": self.active})
        self.note(role, f"proposes version {version}: {changes[0]}")

    def evaluate(self, role: str, version: int, work) -> dict:
        """Both texts on the same fresh cases, by the judge. The cases are used up as soon as they are handed out, also when the work breaks off: then the proposal has failed."""
        new = self._find(version)
        self.need(role == "judge", role, "whoever proposes does not judge")
        self.need(new["status"] == OPEN and sha(new["text"]) == new["sha256"], role, "not the text that was proposed")
        old = self._find(new["replaces"])
        self.need(sha(old["text"]) == old["sha256"], role, "the text of the version before was changed")
        self.need(judge_digest(self.state["book"]) == self.state["judge"], role, "the scorer, the cases or the rules were changed after the start")
        self.need(self.state["sets"]["fresh"] == "fresh", role, "no fresh cases are left")
        units, key = skills.load(HOME / "fresh")
        self.state["sets"]["fresh"], new["status"] = "used up", JUDGED
        new["result"] = {"old": None, "new": None, "newly wrong": [], "new severe": [], "met": False}
        try:
            results = [{u["id"]: skills.judge(work(v["text"], u), u, key[u["id"]], skills.standard()) for u in units} for v in (old, new)]
        except Exception as error:
            self.note(role, f"version {version}: broken off ({type(error).__name__}); rule not met")
            raise
        new["result"] = compare(*results, self.state["book"])
        self.note(role, f"version {version}: {new['result']['old']} to {new['result']['new']} of {len(units)} right; rule {'met' if new['result']['met'] else 'not met'}")
        return copy.deepcopy(new["result"])

    def release(self, role: str) -> None:
        """The curator lets the used-up cases become used ones: only then may a proposer learn from them."""
        self.need(role == "curator" and self.state["sets"]["fresh"] == "used up", role, "only the curator releases cases, and only after a judgement")
        self.state["sets"]["fresh"] = "used"
        self.note(role, "releases the fresh cases of this judgement as used ones")

    def decide(self, role: str, version: int, yes: bool) -> None:
        """Only the owner puts a version in use, and only one that met the rule."""
        new = self._find(version)
        self.need(role == self.state["book"]["owner"], role, "only the owner decides")
        self.need(new["status"] == JUDGED and new["result"]["met"] if yes else new["status"] in (OPEN, JUDGED), role, "not judged, or the rule is not met" if yes else "nothing to reject")
        self.need(not yes or sha(new["text"]) == new["sha256"], role, "not the text that was judged")
        if yes:
            self._active()["status"] = ENDED
        new["status"] = ACTIVE if yes else REJECTED
        self.note(role, f"version {version} {'is in use' if yes else 'is rejected'}")

    def go_back(self, role: str) -> None:
        """The version before is in use again; nothing is deleted."""
        now = self._active()
        self.need(role == self.state["book"]["owner"] and now["replaces"] is not None, role, "only the owner goes back, and only to a version before")
        before = self._find(now["replaces"])
        self.need(sha(before["text"]) == before["sha256"], role, "the text of the version before was changed")
        now["status"], self._find(now["replaces"])["status"] = ENDED, ACTIVE
        self.note(role, f"back from version {now['version']} to version {now['replaces']}")


def compare(old: dict, new: dict, book: dict) -> dict:
    """The rule that was fixed before: enough more right, nothing newly wrong, no new severe mistake."""
    right = [sum(not r for r in result.values()) for result in (old, new)]
    newly = sorted(n for n in old if not old[n] and new[n])
    severe = sorted(n for n in new if set(new[n]) & set(book["severe"]) and not set(old[n]) & set(book["severe"]))
    limit = book["rule"]
    return {"old": right[0], "new": right[1], "newly wrong": newly, "new severe": severe,
            "met": right[1] - right[0] >= limit["more_right"] and len(newly) <= limit["newly_wrong"] and len(severe) <= limit["new_severe"]}
