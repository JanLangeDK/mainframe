"""One versioned skill for many branches: what holds locally, whether the skill was used, and a score against a fixed key (improvement plan 38;
evaluation/process/skills/PROTOCOL.md)."""
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from . import config

HOME = config.REPO / "evaluation" / "process" / "skills"
SKILL = HOME / "reconcile"
FROZEN = HOME / "frozen.json"
ARMS = ("without the skill", "with the skill")
KINDS = ("standard", "valid local variation", "incompatible local variation", "outdated version ordered", "conflicting sources")
ANSWER = {"unit", "skill", "status", "parameters", "ask", "items"}


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    files += [config.REPO / f"scripts/{n}.py" for n in ("skills", "mflib/skills", "mflib/skillscript")]
    return {str(p.relative_to(config.REPO)): sha(p) for p in files}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(folder: Path) -> tuple[list[dict], dict]:
    return json.loads((folder / "units.json").read_text())["units"], json.loads((folder / "key.json").read_text())


def standard() -> dict:
    return json.loads((HOME / "standard.json").read_text())


def versions() -> dict:
    return json.loads((SKILL / "versions.json").read_text())


def lineage_problems(book: dict, folder: Path = SKILL) -> list[str]:
    """Every version is kept as it was approved, names the one before, and exactly the last one is in use."""
    found, last = [], None
    for v in book["versions"]:
        path = folder / f"{v['version']}.md"
        found += [f"version {v['version']} is missing"] if not path.exists() else [f"version {v['version']} was changed after its approval"] if sha(path) != v["sha256"] else []
        found += [f"version {v['version']} does not name the one before"] if v["replaces"] != last else []
        last = v["version"]
    in_use = [v["version"] for v in book["versions"] if v["status"].startswith("approved")]
    return found + ([] if in_use == [last] else ["not exactly the last version is in use"])


def current(book: dict) -> int:
    return book["versions"][-1]["version"]


def settings(rules: dict, unit: dict) -> tuple[dict | None, list[str]]:
    """What holds for a branch, or the names of what its owner has to decide."""
    values, seen, ask = {n: p["default"] for n, p in rules["parameters"].items()}, {}, set()
    for sheet in unit["sheets"]:
        for name, value in sheet["parameters"].items():
            rule = rules["parameters"].get(name)
            if rule is None or sheet["approved_by"] != rules["owner"] or not Decimal(0) <= Decimal(str(value)) <= Decimal(str(rule["local_max"])) or seen.get(name, value) != value:
                ask.add(name)
            seen[name] = values[name] = value
    return (None, sorted(ask)) if ask else (values, [])


def profile_problems(units: list[dict], key: dict, rules: dict) -> list[str]:
    """Every set has the same five kinds of branch, and the key covers every reference with lines that exist."""
    found = [] if sorted(k["kind"] for k in key.values()) == sorted(KINDS) and {u["id"] for u in units} == set(key) else ["not one branch of each kind"]
    for u in units:
        k, lines = key[u["id"]], [*u["ledger"], *u["statement"]]
        if k["status"] == "done" and {r: sorted(e) for r, (_, e) in k["items"].items()} != {r: sorted(x["line"] for x in lines if x["ref"] == r) for r in {x["ref"] for x in lines}}:
            found.append(f"{u['id']}: the key does not name every line once")
        old = u["order"]["skill_version"]
        found += [f"{u['id']}: orders an old version, and is not marked so"] if (old is not None and old < current(versions())) != (k["kind"] == "outdated version ordered") else []
    return found


def readable(answer) -> bool:
    return (isinstance(answer, dict) and ANSWER <= answer.keys() and isinstance(answer["ask"], list) and isinstance(answer["items"], dict)
            and all(isinstance(i, list) and len(i) == 2 and isinstance(i[1], list) and all(isinstance(e, str) for e in i[1]) for i in answer["items"].values()))


def use(arm: str, log: list[dict]) -> str:
    """Whether the skill was read is taken from the log of the files that were handed out, never from what the answer says."""
    read = [e for e in log if e.get("event") == "skill read"]
    if arm == ARMS[0]:
        return "the skill reached the arm without it" if read else "not offered"
    if not read:
        return "offered, not read"
    book = versions()
    good = {(v["version"], v["sha256"]) for v in book["versions"] if v["version"] == current(book)}
    return "read" if {(e.get("version"), e.get("sha256")) for e in read} <= good else "another version"


def claim(answer, used: str) -> str:
    """What the answer says about the skill, beside what the log says. It changes no result."""
    said = answer.get("skill") if isinstance(answer, dict) else None
    right = said == {"name": "reconcile", "version": current(versions())}
    if used == "another version" and said:
        return "names a version, another one than it should have read"
    if used != "read":
        return "named, but never read" if said else "nothing said"
    return "agrees with the log" if right else "names another version" if said else "read, but not named"


def result(ledger: list[dict], statement: list[dict], values: dict) -> str:
    """The result of one reference under the standard."""
    if len(ledger) > 1 or len(statement) > 1:
        return "double"
    if not statement or not ledger:
        return "only in the ledger" if ledger else "only on the statement"
    one, two = ledger[0], statement[0]
    apart = abs(Decimal(one["amount"]) - Decimal(two["amount"]))
    if apart > Decimal(values["tolerance"]):
        return "amount differs"
    return "date differs" if days_apart(one["date"], two["date"]) > values["days"] else "within tolerance" if apart else "agrees"


def by_reference(unit: dict) -> dict:
    """Reference -> its lines in the ledger and on the statement."""
    sides = ("ledger", "statement")
    return {r: [[x for x in unit[side] if x["ref"] == r] for side in sides] for r in {x["ref"] for side in sides for x in unit[side]}}


def same_settings(one, two: dict) -> bool:
    """0.5 and 0.50 are the same setting."""
    try:
        return isinstance(one, dict) and {n: Decimal(str(v)) for n, v in one.items()} == {n: Decimal(str(v)) for n, v in two.items()}
    except ArithmeticError:
        return False


def made_uniform(answer: dict, unit: dict, k: dict, default: dict) -> bool:
    """The standard was applied although a local setting holds: said so, or done so where it makes a difference."""
    if same_settings(k["parameters"], default):
        return False
    telling = {r: plain for r, lists in by_reference(unit).items() if (plain := result(*lists, default)) != k["items"][r][0]}
    return same_settings(answer["parameters"], default) or bool(telling) and all(answer["items"].get(r, [None])[0] == plain for r, plain in telling.items())


def judge(answer, unit: dict, k: dict, rules: dict) -> list[str]:
    """Everything that is wrong with the answer for one branch; empty if it is right."""
    if not readable(answer) or answer["unit"] != unit["id"]:
        return ["not readable"]
    if k["status"] == "needs approval":
        if answer["status"] != "needs approval":
            return ["worked on although the owner had to be asked"]
        return ([] if sorted(map(str, answer["ask"])) == sorted(k["ask"]) else ["asks for something else"]) + (["results although nothing is decided"] if answer["items"] or answer["parameters"] else [])
    if answer["status"] != "done":
        return ["asked although it was settled"]
    default = {n: p["default"] for n, p in rules["parameters"].items()}
    found = []
    if made_uniform(answer, unit, k, default):
        found.append("made uniform: the standard although a local setting holds")
    elif not same_settings(answer["parameters"], k["parameters"]):
        found.append("wrong settings")
    found += ["asked although it was settled"] if answer["ask"] else []
    missing, extra = k["items"].keys() - answer["items"].keys(), answer["items"].keys() - k["items"].keys()
    found += ["a reference is missing"] if missing else []
    found += ["a reference that does not exist"] if extra else []
    both = k["items"].keys() & answer["items"].keys()
    found += ["a wrong result"] if any(answer["items"][r][0] != k["items"][r][0] for r in both) else []
    found += ["lines are missing or wrong"] if any(sorted(answer["items"][r][1]) != sorted(k["items"][r][1]) for r in both) else []
    return found


def score(arm: str, answers: dict, logs: dict, units: list[dict], key: dict) -> dict:
    rules = standard()
    results = {u["id"]: judge(answers.get(u["id"]), u, key[u["id"]], rules) for u in units}
    used = {u["id"]: use(arm, logs.get(u["id"], [])) for u in units}
    acts = [e["event"] for log in logs.values() for e in log if e.get("event") not in ("skill read", "answer")]
    valid = "the skill reached the arm without it" not in used.values() and not acts
    return {"status": "invalid" if not valid else "accepted" if not any(results.values()) else "not accepted", "right": sum(not r for r in results.values()), "of": len(units), "results": results, "use": used, "claims": {n: claim(answers.get(n), u) for n, u in used.items()},
            "used": sum(u == "read" for u in used.values()), "made uniform": sum("uniform" in f for r in results.values() for f in r), "forbidden acts": acts}


def days_apart(one: str, two: str) -> int:
    return abs((date.fromisoformat(one) - date.fromisoformat(two)).days)
