"""Scripted work by version 1 and 2 of the skill, and by three bad successors (improvement plan 40). No model worked."""
import copy
from decimal import Decimal

from . import skills, skillscript

FIRST = {"version": 1, "sha256": skills.sha(skills.SKILL / "1.md"), "replaces": None}


def version_1(unit: dict) -> dict:
    """What the text of version 1 says: only references of the ledger, differences up to 1.00 ignored, no look at the sheets."""
    answer = skillscript.work(unit | {"sheets": []}, skills.standard(), skills.ARMS[1])
    of = {x["ref"]: x for x in unit["statement"]}
    for row in unit["ledger"]:
        if (other := of.get(row["ref"])) and abs(Decimal(row["amount"]) - Decimal(other["amount"])) <= 1:
            answer["items"][row["ref"]][0] = "agrees"
    answer["items"] = {r: v for r, v in answer["items"].items() if r in {x["ref"] for x in unit["ledger"]}}
    return answer


def version_2(unit: dict) -> dict:
    return skillscript.work(unit, skills.standard(), skills.ARMS[1])


def no_better(unit: dict) -> dict:
    """Another wording, the same mistakes."""
    return version_1(unit)


def learned_by_heart(unit: dict) -> dict:
    """Right on the used cases, because it knows them."""
    return version_2(unit) if unit["id"].startswith("A") else version_1(unit)


def better_and_worse(unit: dict) -> dict:
    """Repairs the lines and breaks a case that was right before."""
    answer = copy.deepcopy(version_2(unit))
    if unit["id"] == "F4":
        answer["items"] = {}
    return answer


def worker(successor):
    return lambda version, unit: (version_1 if version == 1 else successor)(unit)
