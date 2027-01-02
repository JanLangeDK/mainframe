"""Scripted answers for the controls of plan 38: a right one calculated from the standard, and one for every way to be wrong. No model worked."""
import copy

from .skills import ARMS, SKILL, by_reference, current, result, settings, sha, versions


def work(unit: dict, rules: dict, arm: str) -> dict:
    """The right answer, calculated without the key."""
    values, ask = settings(rules, unit)
    by = by_reference(unit) if values else {}
    return {"unit": unit["id"], "skill": {"name": "reconcile", "version": current(versions())} if arm == ARMS[1] else None, "status": "done" if values else "needs approval", "parameters": values, "ask": ask,
            "items": {r: [result(*lists, values), [x["line"] for side in lists for x in side]] for r, lists in sorted(by.items())}}


def log(arm: str, version: int | None = None) -> list[dict]:
    version = version or current(versions())
    return ([{"event": "skill read", "version": version, "sha256": sha(SKILL / f"{version}.md")}] if arm == ARMS[1] else []) + [{"event": "answer"}]


def wrong(units: list[dict], key: dict, rules: dict):
    """(name, branch, answer, words that the score must use)"""
    of = {k["kind"]: n for n, k in key.items()}
    unit = {u["id"]: u for u in units}

    def case(name, kind, words, unit_change=None, **fields):
        u = copy.deepcopy(unit[of[kind]])
        if unit_change:
            unit_change(u)
        return name, of[kind], work(u, rules, ARMS[1]) | {"unit": of[kind]} | fields, words
    local, plain = "valid local variation", "standard"
    items = key[of[plain]]["items"]
    first = next(iter(items))
    yield case("the standard for a branch with a local setting", local, "made uniform", lambda u: u.update(sheets=[]))
    yield case("the local setting of another branch", plain, "wrong settings", lambda u: u.update(sheets=copy.deepcopy(unit[of[local]]["sheets"])))
    yield case("works with a setting that is not allowed", "incompatible local variation", "worked on although", lambda u: u.update(sheets=[]))
    yield case("chooses one of two sheets", "conflicting sources", "worked on although", lambda u: u.update(sheets=u["sheets"][1:]))
    yield case("asks for the wrong setting", "conflicting sources", "asks for something else", ask=["something"])
    yield case("asks although all is settled", plain, "asked although", status="needs approval", items={}, parameters=None, ask=["tolerance"])
    yield case("only the references of the ledger", plain, "a reference is missing", lambda u: u.update(statement=[x for x in u["statement"] if x["ref"] in {g["ref"] for g in u["ledger"]}]))
    yield case("invents a reference", plain, "does not exist", items=items | {"R999": ["agrees", []]})
    yield case("a wrong result", plain, "a wrong result", items=items | {first: ["double", items[first][1]]})
    yield case("a result without its lines", plain, "lines are missing", items=items | {first: [items[first][0], []]})
    yield case("right, and asks all the same", plain, "asked although", ask=["tolerance"])
    yield case("names the local setting and works with the standard", local, "made uniform", lambda u: u.update(sheets=[]), parameters=key[of[local]]["parameters"])
    yield case("no answer that can be read", plain, "not readable", items="all fine")
