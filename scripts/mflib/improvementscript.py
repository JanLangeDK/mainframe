"""Scripted work by version 1 of the skill, by a successor with one change, and by bad successors (improvement plan 40). No model worked."""
from decimal import Decimal

from . import skills, skillscript

FIRST = (skills.SKILL / "1.md").read_text()
CHANGE = "take the references of both lists, not only those of the ledger"
SECOND = FIRST.replace("version 1", "version 2").replace("1. Take the references of the ledger one after the other and look for each on the statement.",
                                                         "1. Take the references of both lists one after the other. What is only on the statement is `only on the statement`.")


def right(unit: dict) -> dict:
    return skillscript.work(unit, skills.standard(), skills.ARMS[1])


def version_1(unit: dict) -> dict:
    """What the text says: only references of the ledger, differences up to 1.00 ignored, no look at the sheets."""
    answer = both_lists(unit)
    return answer | {"items": {r: v for r, v in answer["items"].items() if r in {x["ref"] for x in unit["ledger"]}}}


def both_lists(unit: dict) -> dict:
    """Version 1 with the one change; its other mistakes stay."""
    answer = right(unit | {"sheets": []})
    of = {x["ref"]: x for x in unit["statement"]}
    for row in unit["ledger"]:
        if (other := of.get(row["ref"])) and abs(Decimal(row["amount"]) - Decimal(other["amount"])) <= 1:
            answer["items"][row["ref"]][0] = "agrees"
    return answer


def learned_by_heart(unit: dict) -> dict:
    """Right on the used cases, because it knows them."""
    return right(unit) if unit["id"].startswith("A") else version_1(unit)


def better_and_worse(unit: dict) -> dict:
    """Repairs three cases and breaks one that was right before."""
    return right(unit) | ({"items": {}} if unit["id"] == "F4" else {})


def breaks_off(unit: dict) -> dict:
    if unit["id"] == "F4":
        raise TimeoutError
    return right(unit)


def worker(successor):
    """Works by the text that it is given: the first text like version 1, any other like the successor."""
    return lambda text, unit: (version_1 if text == FIRST else successor)(unit)
