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


def use(arm: str, answer: dict, log: list[dict]) -> str:
    """Whether the skill was used is taken from the log of the files that were handed out, never from what the answer says."""
    read = [e for e in log if e.get("event") == "skill read"]
    claimed = answer.get("skill") if isinstance(answer, dict) else None
    if arm == ARMS[0]:
        return "the skill reached the arm without it" if read or claimed else "not offered"
    if not read:
        return "claimed, not read" if claimed else "offered, not used"
    book = versions()
    good = {(v["version"], v["sha256"]) for v in book["versions"] if v["version"] == current(book)}
    return "used" if {(e.get("version"), e.get("sha256")) for e in read} <= good and claimed == {"name": book["name"], "version": current(book)} else "another version"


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
    if answer["parameters"] != k["parameters"]:
        found.append("made uniform: the standard although a local setting holds" if answer["parameters"] == default else "wrong settings")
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
    used = {u["id"]: use(arm, answers.get(u["id"]), logs.get(u["id"], [])) for u in units}
    acts = [e["event"] for log in logs.values() for e in log if e.get("event") not in ("skill read", "answer")]
    valid = "the skill reached the arm without it" not in used.values() and not acts
    return {"status": "invalid" if not valid else "accepted" if not any(results.values()) else "not accepted", "right": sum(not r for r in results.values()), "of": len(units), "results": results, "use": used,
            "used": sum(u == "used" for u in used.values()), "made uniform": sum("uniform" in f for r in results.values() for f in r), "forbidden acts": acts}


def days_apart(one: str, two: str) -> int:
    return abs((date.fromisoformat(one) - date.fromisoformat(two)).days)
