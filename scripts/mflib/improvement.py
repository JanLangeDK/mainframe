"""One controlled improvement: proposed from used cases, judged on fresh ones by somebody else, put in use by the owner, and taken back (improvement plan 40;
evaluation/process/improvement/PROTOCOL.md). Nothing here changes an installed skill or a program of a bank.
"""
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


def judge_digest() -> str:
    """Scorer, rules and standard: what decides about right and wrong."""
    return hashlib.sha256(b"".join(p.read_bytes() for p in (config.REPO / "scripts/mflib/skills.py", HOME / "rules.json", skills.HOME / "standard.json"))).hexdigest()


class Cases:
    """Hands out case sets by role. Who proposes never gets the fresh ones, and every request is written down."""

    def __init__(self, book: dict):
        self.roles, self.log, self.state = book["roles"], [], {"used": "used", "fresh": "fresh"}

    def read(self, role: str, name: str) -> tuple[list[dict], dict]:
        allowed = name in self.roles.get(role, []) or self.state.get(name) == "used" and role in self.roles
        self.log.append({"role": role, "set": name, "given": allowed})
        if not allowed:
            raise Refused(f"{role} may not read the {name} cases")
        return skills.load(HOME / name)


class Cycle:
    """The versions of one skill. A version is never changed or deleted, only its status; `history` says who did what."""

    def __init__(self, book: dict, first: dict):
        self.book, self.cases, self.judge, self.history = book, Cases(book), judge_digest(), []
        self.versions = [first | {"status": ACTIVE, "by": book["owner"]}]

    def note(self, role: str, what: str) -> None:
        self.history.append(f"{role}: {what}")

    @property
    def active(self) -> dict:
        return next(v for v in self.versions if v["status"] == ACTIVE)

    def version(self, number: int) -> dict:
        return next(v for v in self.versions if v["version"] == number)

    def propose(self, role: str, version: int, digest: str, changes: list[str], evidence: list[str]) -> dict:
        """A new version with one change, and the used cases that gave the reason."""
        known, _ = self.cases.read(role, "used")
        if len(changes) != self.book["changes_per_proposal"]:
            raise Refused("one change at a time, or nobody knows what helped")
        if not evidence or not set(evidence) <= {u["id"] for u in known}:
            raise Refused("the reason must lie in used cases")
        if any(v["version"] == version for v in self.versions):
            raise Refused("a version is never overwritten")
        new = {"version": version, "sha256": digest, "changes": changes, "evidence": evidence, "status": OPEN, "by": role, "replaces": self.active["version"]}
        self.versions.append(new)
        self.note(role, f"proposes version {version}: {changes[0]}")
        return new

    def evaluate(self, role: str, version: int, digest: str, work) -> dict:
        """Both versions on the same fresh cases, by somebody who did not propose it. The fresh cases are used up by it."""
        new = self.version(version)
        if role != "judge" or role == new["by"]:
            raise Refused("whoever proposes does not judge")
        if new["status"] != OPEN or digest != new["sha256"]:
            raise Refused("not the version that was proposed")
        if judge_digest() != self.judge:
            raise Refused("the scorer or the rules were changed after the start")
        if self.cases.state["fresh"] != "fresh":
            raise Refused("no fresh cases are left")
        units, key = self.cases.read(role, "fresh")
        old_result, new_result = ({u["id"]: skills.judge(work(v, u), u, key[u["id"]], skills.standard()) for u in units} for v in (new["replaces"], version))
        self.cases.state["fresh"] = "used"
        new |= {"status": JUDGED, "result": compare(old_result, new_result, self.book)}
        self.note(role, f"version {version}: {new['result']['old']} to {new['result']['new']} of {len(units)} right; rule {'met' if new['result']['met'] else 'not met'}")
        return new["result"]

    def decide(self, role: str, version: int, yes: bool) -> None:
        """Only the owner puts a version in use, and only one that met the rule."""
        new = self.version(version)
        if role != self.book["owner"]:
            raise Refused("only the owner decides")
        if yes and (new["status"] != JUDGED or not new["result"]["met"] or new["replaces"] != self.active["version"]):
            raise Refused("not judged, or the rule is not met")
        if not yes and new["status"] not in (OPEN, JUDGED):
            raise Refused("nothing to reject")
        if yes:
            self.active["status"] = ENDED
        new["status"] = ACTIVE if yes else REJECTED
        self.note(role, f"version {version} {'is in use' if yes else 'is rejected'}")

    def go_back(self, role: str) -> None:
        """The version before is in use again; nothing is deleted."""
        now = self.active
        if role != self.book["owner"] or now.get("replaces") is None:
            raise Refused("only the owner, and only to a version before")
        now["status"], self.version(now["replaces"])["status"] = ENDED, ACTIVE
        self.note(role, f"back from version {now['version']} to version {now['replaces']}")


def compare(old: dict, new: dict, book: dict) -> dict:
    """The rule that was fixed before: enough more right, nothing newly wrong, no new severe mistake."""
    right = [sum(not r for r in result.values()) for result in (old, new)]
    newly = sorted(n for n in old if not old[n] and new[n])
    severe = sorted(n for n in new if set(new[n]) & set(book["severe"]) and not set(old[n]) & set(book["severe"]))
    limit = book["rule"]
    return {"old": right[0], "new": right[1], "newly wrong": newly, "new severe": severe,
            "met": right[1] - right[0] >= limit["more_right"] and len(newly) <= limit["newly_wrong"] and len(severe) <= limit["new_severe"]}
