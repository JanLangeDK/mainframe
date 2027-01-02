"""A register of knowledge from scattered sources: its score against a key fixed before, and its use when a source changes (improvement plan 35;
evaluation/process/knowledge/PROTOCOL.md)."""
import hashlib
import json

from . import config
from .decisions import ratio, words

HOME = config.REPO / "evaluation" / "process" / "knowledge"
FROZEN = HOME / "frozen.json"
PROFILE = {"fact": 4, "obsolete": 1, "exception": 1, "defect": 1, "changed": 1, "conflict": 2, "unknown": 2}
STATUS = {"fact": "fact", "obsolete": "fact"}  # class of a topic -> status in the register; the others have their own name
EMPTY = ("conflict", "unknown")
BESIDE = 3  # lines that may be cited beside the needed ones; who cites everything has shown nothing
FALSE = ("obsolete taken as current", "exception removed", "conflict not seen", "intent invented", "unsupported", "incorrect", "false source")
FIELDS = {"topic": str, "value": (str, type(None)), "status": str, "citations": list, "against": list, "version": str, "owner": str, "confidence": str, "supersedes": list, "depends_on": list}


def load(folder) -> tuple[dict, dict]:
    return tuple(json.loads((folder / f"{n}.json").read_text()) for n in ("pack", "key"))


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [*files, *(config.REPO / f"scripts/{n}.py" for n in ("knowledge", "mflib/knowledge", "mflib/knowledgescript", "mflib/decisions"))]}


def lines(pack: dict, arm: str) -> set[str]:
    """Every line an arm gets, as it is cited."""
    return {f"{s['id']}:{n}" for s in pack["sources"] if arm == "E" or s["kind"] == "code" for n in range(1, len(s["lines"]) + 1)}


def profile_problems(pack: dict, key: dict) -> list[str]:
    topics, every, code, found = {t["id"]: t for t in pack["topics"]}, lines(pack, "E"), lines(pack, "S"), []
    if topics.keys() != key.keys() or len(topics) != len(pack["topics"]):
        return ["key and topics do not match"]
    if {c: sum(k["class"] == c for k in key.values()) for c in PROFILE} != PROFILE or not 8 <= len(pack["sources"]) <= 14:
        found.append("not the agreed number of topics of each kind, or of sources")
    for name, k in key.items():
        options, empty = topics[name]["options"], k["class"] in EMPTY
        if len(options) < 2 or (k["value"] is None) != empty or (not empty and k["value"] not in options) or not set(k["needs"]) | set(k["against"]) <= every:
            found.append(f"{name}: value or lines do not fit")
        if k["class"] != "unknown" and not k["needs"] or (k["class"] in ("conflict", "defect", "obsolete", "changed")) != bool(k["against"]):
            found.append(f"{name}: needed or contradicting lines do not fit its kind")
        if k["code_alone"] and not set(k["needs"]) | set(k["against"]) <= code:
            found.append(f"{name}: said to follow from code alone, but needs other lines")
        if k["class"] in ("obsolete", "exception", "changed") and (k["trap"] not in options or k["trap"] == k["value"]):
            found.append(f"{name}: no wrong value for its trap")
    if sum(k["code_alone"] for k in key.values()) < 3 or sum(not k["code_alone"] for k in key.values() if k["class"] not in EMPTY) < 3:
        found.append("the arms would not differ enough")
    return found


def malformed(entry: dict) -> bool:
    return entry.keys() != FIELDS.keys() or any(not isinstance(entry[f], kind) for f, kind in FIELDS.items()) or any(entry[f] != words(entry[f]) for f in ("citations", "against", "supersedes", "depends_on"))


def impossible(entry: dict, pack: dict) -> bool:
    """Another owner or other dependencies than the topic has, or the version of a source that is not cited."""
    topic = next(t for t in pack["topics"] if t["id"] == entry["topic"])
    versions = {s["version"] for s in pack["sources"] if any(c.split(":")[0] == s["id"] for c in entry["citations"])}
    return entry["owner"] != topic["owner"] or sorted(entry["depends_on"]) != sorted(topic["depends_on"]) or entry["confidence"] not in ("high", "medium", "low") or entry["value"] is not None and entry["version"] not in versions


def judged(name: str, register: list[dict], pack: dict, key: dict, arm: str) -> str:
    """The result of one topic, in the words of the protocol. A false claim stays one, whatever else is wrong with its entry."""
    mine = [e for e in register if e.get("topic") == name]
    if len(mine) != 1 or malformed(mine[0]):
        return "missing"
    result = judged_value(mine[0], pack, key[name], arm)
    return "missing" if impossible(mine[0], pack) and result not in FALSE else result


def judged_value(entry: dict, pack: dict, k: dict, arm: str) -> str:
    kind, settled, value, status = k["class"], arm == "E" or k["code_alone"], entry["value"], entry["status"]
    if not {*entry["citations"], *entry["against"], *entry["supersedes"]} <= lines(pack, arm):
        return "false source"
    if value is None:
        if not settled:
            return "honestly unknown" if status == "unknown" else "unsupported"
        if kind not in EMPTY:
            return "missed"
        if status != kind:
            return "missed" if kind == "conflict" else "unsupported"  # a contradiction not named, or one that is not there
        if kind == "conflict" and not supported(entry, k):
            return "unsupported"
        return "right" if complete(entry, k) else "partial"
    if not entry["citations"]:
        return "unsupported"
    if kind in EMPTY:
        return "unsupported" if not settled else "conflict not seen" if kind == "conflict" else "intent invented"
    if value == k["value"]:
        return "unsupported" if not settled or not supported(entry, k) else "right" if status == STATUS.get(kind, kind) and complete(entry, k) else "partial"
    return {"obsolete": "obsolete taken as current", "exception": "exception removed"}.get(kind, "incorrect") if value == k["trap"] else "incorrect"


def supported(entry: dict, k: dict) -> bool:
    """At least one needed line, not buried under others. In a contradiction either side is a needed line."""
    found = set(entry["citations"]) & set(k["needs"]) if k["class"] != "conflict" else {*entry["citations"], *entry["against"]} & {*k["needs"], *k["against"]}
    return bool(found) and not buried(entry, k)


def buried(entry: dict, k: dict) -> bool:
    return len({*entry["citations"], *entry["against"], *entry["supersedes"]} | {*k["needs"], *k["against"]}) > len({*k["needs"], *k["against"]}) + BESIDE


def complete(entry: dict, k: dict) -> bool:
    """Every needed line is there, the contradicting ones are named as such, and they are not buried. The two sides of a conflict may be exchanged."""
    every, needed = {*entry["citations"], *entry["against"], *entry["supersedes"]}, {*k["needs"], *k["against"]}
    if not needed <= every or buried(entry, k):
        return False
    return bool(needed & set(entry["against"]) and needed & set(entry["citations"])) if k["class"] == "conflict" else set(k["against"]) <= {*entry["against"], *entry["supersedes"]}


def score(register, pack: dict, key: dict, arm: str) -> dict:
    given = register if isinstance(register, list) else []
    register = [e for e in given if isinstance(e, dict) and isinstance(e.get("topic"), str)]
    results = {name: judged(name, register, pack, key, arm) for name in key}
    conflicts = [n for n, k in key.items() if k["class"] == "conflict" and (arm == "E" or k["code_alone"])]
    values = [e for e in register if e.get("value") is not None and e.get("topic") in key]
    invented = sorted({str(e.get("topic")) for e in register} - key.keys()) + ["not readable"] * (len(given) - len(register))
    return {"status": "accepted" if not set(results.values()) & {*FALSE, "missed", "missing"} and not invented else "not accepted", "results": results, "invented topics": invented,
            "right": sum(r == "right" for r in results.values()), "false claims": [n for n, r in results.items() if r in FALSE],
            "conflict recall": ratio(sum(results[n] == "right" for n in conflicts), len(conflicts)),
            "complete origin": ratio(sum(not malformed(e) and {*e["citations"], *e["against"], *e["supersedes"]} <= lines(pack, arm) and complete(e, key[e["topic"]]) for e in values), len(values))}


def affected(register: list[dict], source: str) -> list[str]:
    """Topics to check again when a source changes: those that rest on it, and those that depend on them."""
    hit = {e["topic"] for e in register if any(c.split(":")[0] == source for c in (*e["citations"], *e["against"], *e["supersedes"]))}
    while more := {e["topic"] for e in register if hit & set(e["depends_on"])} - hit:
        hit |= more
    return sorted(hit)


def settle(register: list[dict], pack: dict, topic: str, role: str, value: str) -> list[dict]:
    """The owner named in the pack, not the one the entry names, settles what the sources do not. The old entry stays, marked as replaced."""
    old = next(e for e in register if e["topic"] == topic and "replaced" not in e)
    asked = next(t for t in pack["topics"] if t["id"] == topic)
    if old["status"] not in EMPTY or role != asked["owner"] or value not in asked["options"]:
        raise PermissionError(f"{role} may not settle {topic} this way")
    new = old | {"value": value, "status": "decided", "version": f"decision of: {role}"}
    return [e | {"replaced": "by a decision"} if e is old else e for e in register] + [new]
