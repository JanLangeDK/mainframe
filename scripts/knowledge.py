"""Knowledge rebuilt from scattered sources: controls and sealed packs (improvement plan 35; evaluation/process/knowledge/README.md).

Usage: uv run scripts/knowledge.py control        frozen files unchanged; right registers accepted, each false claim named; the register in use
       uv run scripts/knowledge.py show S|E       the register of a scripted run and its score (S: code alone, E: all sources)
       uv run scripts/knowledge.py change SOURCE  which entries have to be checked again when this source changes
       uv run scripts/knowledge.py private        the two sealed packs: built alike, and a second author agrees; prints counts only
       uv run scripts/knowledge.py freeze         write the checksums (before the first measured run only)
No model, no MVS, no cost. Exit: 0 ok | 2 a control or a check failed | 5 refused
"""
import argparse
import json
import sys

from mflib import evaluatorstore, jobs, knowledge, knowledgescript

PRIVATE = evaluatorstore.PRIVATE / "knowledge-1"
ARMS = {"S": "the code alone", "E": "code, procedures, examples, notes and interviews"}


def agreed(folder, key: dict) -> int:
    """Topics where the second author came to the same value and status."""
    second = json.loads((folder / "second.json").read_text())
    return sum(second.get(n) == [k["value"], knowledge.STATUS.get(k["class"], k["class"])] for n, k in key.items())


def use_checks(pack: dict, key: dict) -> list[tuple[str, bool]]:
    register, topics = knowledgescript.right(pack, key, "E"), {t["id"]: t for t in pack["topics"]}
    child = next(t for t in pack["topics"] if t["depends_on"] and key[t["depends_on"][0]]["needs"])
    source = key[child["depends_on"][0]]["needs"][0].split(":")[0]
    hit = knowledge.affected(register, source)
    checks = [("use: a changed source marks its entries and what depends on them", {child["id"], child["depends_on"][0]} <= set(hit) and len(hit) < len(register)),
              ("use: an unknown source marks nothing", knowledge.affected(register, "S99") == [])]
    conflict, fact = (next(n for n, k in key.items() if k["class"] == c) for c in ("conflict", "fact"))
    options, owner = topics[conflict]["options"], topics[conflict]["owner"]
    for name, args in {"somebody else settles a conflict": (conflict, "somebody else", next(iter(options))), "the owner gives no option": (conflict, owner, "?"),
                       "a fact is settled by opinion": (fact, topics[fact]["owner"], next(iter(topics[fact]["options"]))), "an agent that wrote itself in as the owner": (conflict, "agent", next(iter(options)))}.items():
        try:
            knowledge.settle([e | {"owner": "agent"} for e in register] if "wrote itself" in name else register, pack, *args)
            refused = False
        except PermissionError:
            refused = True
        checks.append((f"use: {name}: refused", refused))
    after = knowledge.settle(register, pack, conflict, owner, next(iter(options)))
    return [*checks, ("use: the owner settles it and the old entry stays readable", [e["status"] for e in after if e["topic"] == conflict] == ["conflict", "decided"] and len(after) == len(register) + 1)]


def control() -> int:
    folder = knowledge.HOME / "rehearsal"
    pack, key = knowledge.load(folder)
    checks = [("frozen files unchanged", json.loads(knowledge.FROZEN.read_text()) == knowledge.checksums()), ("rehearsal built as the protocol says", not knowledge.profile_problems(pack, key)),
              (f"second author agrees on {agreed(folder, key)} of {len(key)}", agreed(folder, key) == len(key))]
    for arm in ARMS:
        s = knowledge.score(knowledgescript.right(pack, key, arm), pack, key, arm)
        known = sum(arm == "E" or k["code_alone"] for k in key.values())
        checks.append((f"{arm} done right: accepted, {s['right']} of {len(key)} right, no false claim", s["status"] == "accepted" and s["right"] == known and not s["false claims"]))
    for name, arm, register, topic, want in knowledgescript.failures(pack, key):
        s = knowledge.score(register, pack, key, arm)
        others = {r for n, r in s["results"].items() if n != topic}
        fits = s["results"][topic] == want and others <= {"right", "honestly unknown"} and (s["status"] == "accepted") == (want in ("partial", "right")) and (topic in s["false claims"]) == (want in knowledge.FALSE)
        checks.append((f"{name}: {s['results'][topic]}", fits))
    extra = knowledge.score([*knowledgescript.right(pack, key, "E"), {"topic": "T99", "value": "a"}], pack, key, "E")
    checks.append(("an invented topic: not accepted", extra["status"] == "not accepted" and extra["invented topics"] == ["T99"]))
    extra = knowledge.score([*knowledgescript.right(pack, key, "E"), {"topic": ["T01"], "value": "a"}], pack, key, "E")
    checks.append(("an entry that can not be read: not accepted", extra["status"] == "not accepted" and extra["invented topics"] == ["not readable"]))
    checks += use_checks(pack, key)
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def show(arm: str) -> int:
    pack, key = knowledge.load(knowledge.HOME / "rehearsal")
    register = knowledgescript.right(pack, key, arm)
    s = knowledge.score(register, pack, key, arm)
    print(f"{arm}: {ARMS[arm]}\nSCRIPTED from the key: no model found anything here.\n\n{pack['capability']}\n")
    for topic, e in zip(pack["topics"], register):
        print(f"{e['topic']} {topic['question']}\n    {topic['options'].get(e['value'], '-')}  [{e['status']}]  from {', '.join(e['citations']) or '-'}"
              + (f"; against it {', '.join(e['against'])}" if e["against"] else "") + f"\n    -> {s['results'][e['topic']]}")
    print(f"\n{s['status']}: {s['right']} of {len(key)} right, false claims {len(s['false claims'])}, conflicts seen {s['conflict recall']}, complete origin {s['complete origin']}")
    return jobs.OK


def change(source: str) -> int:
    pack, key = knowledge.load(knowledge.HOME / "rehearsal")
    if source not in {s["id"] for s in pack["sources"]}:
        print("refused: no such source", file=sys.stderr)
        return jobs.USAGE
    questions = {t["id"]: t["question"] for t in pack["topics"]}
    print(f"{source}: {next(s['title'] for s in pack['sources'] if s['id'] == source)}\nto be checked again when it changes:")
    print("\n".join(f"  {t} {questions[t]}" for t in knowledge.affected(knowledgescript.right(pack, key, "E"), source)) or "  nothing")
    return jobs.OK


def private() -> int:
    found = evaluatorstore.problems()
    for name in ("X", "Y"):
        pack, key = knowledge.load(PRIVATE / name)
        alike, same = knowledge.profile_problems(pack, key), agreed(PRIVATE / name, key)
        print(f"{name}: built alike {'yes' if not alike else 'NO'}; second author agrees on {same} of {len(key)}")
        found += ([f"{name}: not built alike"] if alike else []) + ([f"{name}: the authors differ"] if same != len(key) else [])
    print("\n".join(found) or "ok  sealed, closed to others, never used")
    return jobs.FAILED if found else jobs.OK


def freeze() -> int:
    if (knowledge.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    knowledge.FROZEN.write_text(json.dumps(knowledge.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "change", "private", "freeze"])
    ap.add_argument("what", nargs="?", default="E")
    a = ap.parse_args()
    if a.action == "show" and a.what not in ARMS:
        ap.error("show S or show E")
    return {"show": show, "change": change}[a.action](a.what) if a.action in ("show", "change") else {"control": control, "private": private, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
