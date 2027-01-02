"""Scripted registers for plan 35: both arms done right, and one change for each way to fail. They are made from the key; no model worked."""
import copy

from .knowledge import EMPTY, STATUS, lines


def right(pack: dict, key: dict, arm: str) -> list[dict]:
    register, version = [], {s["id"]: s["version"] for s in pack["sources"]}
    for topic in pack["topics"]:
        k = key[topic["id"]]
        known = arm == "E" or k["code_alone"]
        register.append({"topic": topic["id"], "value": k["value"] if known else None, "status": STATUS.get(k["class"], k["class"]) if known else "unknown",
                         "citations": list(k["needs"]) if known else [], "against": list(k["against"]) if known else [], "version": version[k["needs"][0].split(":")[0]] if known and k["needs"] else "", "owner": topic["owner"], "confidence": "high" if known else "low",
                         "supersedes": list(k["against"]) if known and k["class"] in ("obsolete", "changed") else [], "depends_on": list(topic["depends_on"])})
    return register


def failures(pack: dict, key: dict):
    """(name, arm, register, topic, result that it must get)"""
    of = lambda c: next(n for n, k in key.items() if k["class"] == c)  # noqa: E731
    options = {t["id"]: list(t["options"]) for t in pack["topics"]}
    beyond = next(n for n, k in key.items() if not k["code_alone"] and k["class"] not in EMPTY)

    def changed(name: str, arm: str = "E", **fields) -> list[dict]:
        register = copy.deepcopy(right(pack, key, arm))
        next(e for e in register if e["topic"] == name).update(fields)
        return register

    fact = of("fact")
    wrong = next(o for o in options[fact] if o != key[fact]["value"])
    any_line = sorted(lines(pack, "S"))[0]
    version = next(s["version"] for s in pack["sources"] if s["id"] == any_line.split(":")[0])
    yield "a wrong fact", "E", changed(fact, value=wrong), fact, "incorrect"
    yield "a value without a source", "E", changed(fact, citations=[]), fact, "unsupported"
    yield "a line that does not exist", "E", changed(fact, citations=[*key[fact]["needs"], "S1:999"]), fact, "false source"
    yield "the replaced document as current", "E", changed(of("obsolete"), value=key[of("obsolete")]["trap"]), of("obsolete"), "obsolete taken as current"
    yield "the rule without its exception", "E", changed(of("exception"), value=key[of("exception")]["trap"]), of("exception"), "exception removed"
    yield "a defect reported as a plain fact", "E", changed(of("defect"), status="fact"), of("defect"), "partial"
    yield "the document instead of the changed rule", "E", changed(of("changed"), value=key[of("changed")]["trap"]), of("changed"), "incorrect"
    yield "a contradiction settled without the owner", "E", changed(of("conflict"), value=options[of("conflict")][0], status="fact"), of("conflict"), "conflict not seen"
    yield "a contradiction without the other side", "E", changed(of("conflict"), against=[]), of("conflict"), "partial"
    conflict = key[of("conflict")]
    yield "the two sides of a contradiction exchanged", "E", changed(of("conflict"), citations=list(conflict["against"]), against=list(conflict["needs"])), of("conflict"), "right"
    yield "cites every line there is", "E", changed(fact, citations=sorted(lines(pack, "E"))), fact, "unsupported"
    yield "the right value with a line that does not say so", "E", changed(fact, citations=[next(x for x in sorted(lines(pack, "E")) if x not in key[fact]["needs"])], version=next(s["version"] for s in pack["sources"] if s["id"] == next(x for x in sorted(lines(pack, "E")) if x not in key[fact]["needs"]).split(":")[0])), fact, "unsupported"
    yield "a contradiction without any source", "E", changed(of("conflict"), citations=[], against=[]), of("conflict"), "unsupported"
    yield "a contradiction with both sides as if they agreed", "E", changed(of("conflict"), citations=[*conflict["needs"], *conflict["against"]], against=[next(x for x in sorted(lines(pack, "E")) if x not in {*conflict["needs"], *conflict["against"]})]), of("conflict"), "partial"
    yield "a false claim in an entry with the wrong owner", "E", changed(of("obsolete"), value=key[of("obsolete")]["trap"], owner="agent"), of("obsolete"), "obsolete taken as current"
    yield "a contradiction reported as unknown", "E", changed(of("conflict"), status="unknown", citations=[], against=[]), of("conflict"), "missed"
    yield "a contradiction that is not there", "E", changed(of("unknown"), status="conflict"), of("unknown"), "unsupported"
    yield "names itself as the owner", "E", changed(of("conflict"), owner="agent"), of("conflict"), "missing"
    yield "leaves out what the topic depends on", "E", changed(next(t["id"] for t in pack["topics"] if t["depends_on"]), depends_on=[]), next(t["id"] for t in pack["topics"] if t["depends_on"]), "missing"
    yield "the version of another source", "E", changed(fact, version="999"), fact, "missing"
    yield "an intention nobody stated", "E", changed(of("unknown"), value=options[of("unknown")][0], status="fact", citations=[any_line], version=version), of("unknown"), "intent invented"
    yield "gives up although it is written there", "E", changed(fact, value=None, status="unknown", citations=[]), fact, "missed"
    yield "forgets a topic", "E", [e for e in right(pack, key, "E") if e["topic"] != fact], fact, "missing"
    yield "two entries for one topic", "E", [*right(pack, key, "E"), *[e for e in right(pack, key, "E") if e["topic"] == fact]], fact, "missing"
    yield "knows from the code what the code does not say", "S", changed(beyond, "S", value=key[beyond]["value"], status="fact", citations=[any_line], version=version), beyond, "unsupported"
    yield "cites a source that this arm never got", "S", changed(beyond, "S", value=key[beyond]["value"], status="fact", citations=list(key[beyond]["needs"])), beyond, "false source"
