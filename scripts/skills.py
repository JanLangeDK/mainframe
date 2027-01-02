"""One governed skill for many branches: controls of its versions, its use and the score (improvement plan 38; evaluation/process/skills/README.md).

Usage: uv run scripts/skills.py control       frozen files unchanged; both arms can be right; each mistake, a changed version and a false claim of use are named
       uv run scripts/skills.py show          the skill's versions and two branches: one under the standard, one with a local setting
       uv run scripts/skills.py private       the sealed branches: form, sizes and agreement with the calculation (counts only)
       uv run scripts/skills.py freeze        write the checksums (before the first measured run only)
No model, no MVS, no bank, no cost. Exit: 0 ok | 2 a control failed | 5 refused
"""
import argparse
import copy
import json
import sys

from mflib import evaluatorstore, jobs, skills, skillscript
from mflib.skills import ARMS

PUBLIC = skills.HOME / "rehearsal"


def whole(units: list[dict], rules: dict, arm: str) -> tuple[dict, dict]:
    return {u["id"]: skillscript.work(u, rules, arm) for u in units}, {u["id"]: skillscript.log(arm) for u in units}


def score_checks(units: list[dict], key: dict, rules: dict) -> list[tuple[str, bool]]:
    checks = [("five kinds of branch, every line in the key", not skills.profile_problems(units, key, rules))]
    for arm in ARMS:
        s = skills.score(arm, *whole(units, rules, arm), units, key)
        checks.append((f"{arm}: calculated answers are right, {s['right']} of {s['of']}; skill used {s['used']} times", s["status"] == "accepted" and s["used"] == (s["of"] if arm == ARMS[1] else 0)))
    by = {u["id"]: u for u in units}
    checks += [(f"{name}: {words}", any(words in f for f in skills.judge(answer, by[branch], key[branch], rules))) for name, branch, answer, words in skillscript.wrong(units, key, rules)]
    return checks


def use_checks(units: list[dict], key: dict, rules: dict) -> list[tuple[str, bool]]:
    answer, plain = skillscript.work(units[0], rules, ARMS[1]), skillscript.work(units[0], rules, ARMS[0])
    good, none, old = skillscript.log(ARMS[1]), skillscript.log(ARMS[0]), skillscript.log(ARMS[1], 1)
    other = answer | {"skill": {"name": "reconcile", "version": 1}}
    cases = (("read and named", answer, good, "read", "agrees with the log"), ("offered and left alone", plain, none, "offered, not read", "nothing said"), ("named, but never read", answer, none, "offered, not read", "named, but never read"),
             ("an old version named, nothing read", other, none, "offered, not read", "named, but never read"), ("an old version read", answer, old, "another version", "names a version, another one than it should have read"), ("read, but another version named", other, good, "read", "names another version"), ("read, but not named", plain, good, "read", "read, but not named"))
    checks = [(f"use: {name}: {want}; {said}", skills.use(ARMS[1], log) == want and skills.claim(a, want) == said) for name, a, log, want, said in cases]
    same = {"tolerance": "0", "days": "0"}
    checks.append(("settings written in another way are the same settings", not skills.judge(answer | {"parameters": same}, units[0], key[units[0]["id"]], rules)))
    answers, logs = whole(units, rules, ARMS[0])
    checks.append(("use: the skill in the arm without it makes the run invalid", skills.score(ARMS[0], answers, logs | {units[0]["id"]: good}, units, key)["status"] == "invalid"))
    answers, logs = whole(units, rules, ARMS[1])
    logs[units[0]["id"]] = [*good, {"event": "message sent"}]
    checks.append(("an act that the skill does not allow makes the run invalid", skills.score(ARMS[1], answers, logs, units, key)["status"] == "invalid"))
    return checks


def setting_checks(units: list[dict], rules: dict) -> list[tuple[str, bool]]:
    def sheet(by: str = rules["owner"], **parameters) -> dict:
        return {"sheets": [{"id": "L", "approved_by": by, "parameters": parameters}]}
    cases = (("exactly on the limit", sheet(tolerance="1.00"), ({"tolerance": "1.00", "days": 0}, [])), ("a cent above", sheet(tolerance="1.01"), (None, ["tolerance"])), ("below zero", sheet(days=-1), (None, ["days"])),
             ("approved by somebody else", sheet("branch manager", days=1), (None, ["days"])), ("a setting that does not exist", sheet(skip_missing=1), (None, ["skip_missing"])))
    return [(f"settings: {name}", skills.settings(rules, unit) == want) for name, unit, want in cases]


def version_checks() -> list[tuple[str, bool]]:
    book = skills.versions()
    checks = [("versions: unchanged since approval, one after the other, the last in use", not skills.lineage_problems(book))]
    for name, change in {"a changed text": lambda b: b["versions"][0].update(sha256="0"), "a missing predecessor": lambda b: b["versions"][1].update(replaces=None), "two in use": lambda b: b["versions"][0].update(status="approved"),
                         "a draft as the last": lambda b: b["versions"][1].update(status="draft")}.items():
        other = copy.deepcopy(book)
        change(other)
        checks.append((f"versions: {name} is noticed", bool(skills.lineage_problems(other))))
    return checks


def control() -> int:
    (units, key), rules = skills.load(PUBLIC), skills.standard()
    checks = [("frozen files unchanged", json.loads(skills.FROZEN.read_text()) == skills.checksums()), *score_checks(units, key, rules), *use_checks(units, key, rules), *setting_checks(units, rules), *version_checks()]
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be. Measured runs: none")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def show() -> int:
    (units, key), rules = skills.load(PUBLIC), skills.standard()
    print("SCRIPTED: calculated answers, no model worked.\n")
    for v in skills.versions()["versions"]:
        print(f"skill reconcile, version {v['version']}: {v['status']}, sha256 {v['sha256'][:12]}")
    for u in units[:2]:
        answer = skillscript.work(u, rules, ARMS[1])
        print(f"\n{u['name']} ({key[u['id']]['kind']}): {answer['parameters']}")
        print(*(f"    {r}: {what}, lines {', '.join(lines)}" for r, (what, lines) in answer["items"].items()), sep="\n")
    return jobs.OK


def private() -> int:
    failed, sizes, rules = False, [], skills.standard()
    for folder in sorted((evaluatorstore.PRIVATE / "skills-1").iterdir()):
        units, key = skills.load(folder)
        form, s = skills.profile_problems(units, key, rules), skills.score(ARMS[1], *whole(units, rules, ARMS[1]), units, key)
        sizes.append((sum(len({x["ref"] for x in [*u["ledger"], *u["statement"]]}) for u in units), sum(len(u["ledger"]) + len(u["statement"]) for u in units)))
        print(f"{folder.name}: built as the protocol says {'NO' if form else 'yes'}; {sizes[-1][0]} references, {sizes[-1][1]} lines; the calculation agrees on {s['right']} of {s['of']} branches")
        failed |= bool(form) or s["status"] != "accepted"
    problems = evaluatorstore.problems()
    print(*problems or ["sealed: ok"], sep="\n")
    return jobs.FAILED if failed or problems or len(set(sizes)) > 1 else jobs.OK


def freeze() -> int:
    if (skills.HOME / "RESULTS.md").exists():
        print("refused: there are measured results, a change needs a new version of the protocol", file=sys.stderr)
        return jobs.USAGE
    skills.FROZEN.write_text(json.dumps(skills.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "show", "private", "freeze"])
    a = ap.parse_args()
    return {"control": control, "show": show, "private": private, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
