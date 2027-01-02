"""What ways of working cost as a whole, from lists of runs and events (improvement plan 39; evaluation/process/economics/PROTOCOL.md).

An unknown amount is never zero: it makes the sum a known part, and is named. Runs that failed or stopped stay in the sum.
"""
import csv
import hashlib
import json
import math
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

from . import config

HOME = config.REPO / "evaluation" / "process" / "economics"
FROZEN = HOME / "frozen.json"
MONEY = ("discovery", "preparation", "orchestration", "implementation", "review", "rework", "infrastructure")
NEEDED = (*MONEY, "people")
UNITS = {"people": "minutes", "elapsed": "elapsed minutes"} | dict.fromkeys(MONEY, "usd")
KINDS = ("measured", "estimated", "judged", "simulated", "unavailable")
OUTCOMES = ("right", "wrong", "aborted", "invalid")


def checksums() -> dict:
    files = [p for p in sorted(HOME.rglob("*")) if p.is_file() and p != FROZEN and p.name not in ("README.md", "RESULTS.md")]
    files += [config.REPO / f"scripts/{n}.py" for n in ("economics", "mflib/economics")]
    return {str(p.relative_to(config.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def load(folder: Path) -> tuple[list[dict], list[dict]]:
    return tuple(list(csv.DictReader((folder / f"{name}.csv").read_text().splitlines())) for name in ("runs", "events"))


def problems(runs: list[dict], events: list[dict]) -> list[str]:
    """Why a list can not be added up. Nothing is calculated before this is empty."""
    names, ids = [r["run"] for r in runs], [e["id"] for e in events]
    found = ["the same run twice"] if len(set(names)) != len(names) else []
    found += ["the same event twice"] if len(set(ids)) != len(ids) else []
    found += [f"{r['run']}: unknown outcome" for r in runs if r["outcome"] not in OUTCOMES]
    costs = Counter(("+".join(sorted(e["runs"].split("+"))), e["category"], Fraction(e["amount"]), e["source"]) for e in events if valid_amount(e["amount"]) and not e["part_of"])
    found += [f"{runs}: {category} {float(amount)} twice from the same source" for (runs, category, amount, _), n in costs.items() if n > 1]
    by = {e["id"]: e for e in events}
    for e in events:
        covered = e["runs"].split("+")
        if not set(covered) <= set(names) or len(set(covered)) != len(covered):
            found.append(f"{e['id']}: a run that does not exist, or the same run twice")
        if UNITS.get(e["category"]) != e["unit"]:
            found.append(f"{e['id']}: the unit does not belong to the category")
        if e["kind"] not in KINDS or (e["amount"] == "") != (e["kind"] == "unavailable"):
            found.append(f"{e['id']}: an amount must be a number, or be marked as unavailable")
        elif e["amount"] and not valid_amount(e["amount"]):
            found.append(f"{e['id']}: not an amount")
        whole = by.get(e["part_of"]) if e["part_of"] else None
        if e["part_of"] and (whole is None or whole["part_of"] or whole["runs"] != e["runs"] or whole["unit"] != e["unit"]):
            found.append(f"{e['id']}: part of something that it can not be a part of")
    return found


def valid_amount(text: str) -> bool:
    try:
        return "/" not in text and Fraction(text) >= 0
    except ValueError:
        return False


def totals(runs: list[dict], events: list[dict], needed: tuple | list = NEEDED) -> dict:
    """Per arm: every run that was started, what is known of its cost, and what is missing. Shared amounts are split equally over their runs; a part of another event is not added."""
    if found := problems(runs, events):
        raise ValueError("; ".join(found))
    known, unknown, present = {}, set(), set()
    for e in events:
        if e["part_of"]:
            continue
        covered = e["runs"].split("+")
        for run in covered:
            present.add((run, e["category"]))
            if e["amount"] == "":
                unknown.add((run, e["category"]))
            else:
                known[run, e["unit"]] = known.get((run, e["unit"]), 0) + Fraction(e["amount"]) / len(covered)
    result = {}
    for arm in dict.fromkeys(r["arm"] for r in runs):
        own = [r for r in runs if r["arm"] == arm]
        missing = [(r["run"], c) for r in own for c in sorted({*needed, *(c for _, c in unknown)} - {"elapsed"}) if (r["run"], c) in unknown or c in needed and (r["run"], c) not in present]
        right = sum(r["outcome"] == "right" for r in own)
        usd, minutes, elapsed = (sum(known.get((r["run"], unit), Fraction(0)) for r in own) for unit in ("usd", "minutes", "elapsed minutes"))
        result[arm] = {"started": len(own), "right": right, "tasks": sorted(r["task"] for r in own), "kinds": sorted({e["kind"] for e in events if e["unit"] == "usd" and not e["part_of"] and set(e["runs"].split("+")) & {r["run"] for r in own}}), "usd": usd, "usd complete": all(c == "people" for _, c in missing), "minutes": minutes,
                       "minutes complete": not any(c == "people" for _, c in missing), "elapsed": elapsed, "elapsed runs": sum((r["run"], "elapsed minutes") in known for r in own), "usd per right run": usd / right if right else None, "missing": [f"{r} {c}" for r, c in missing]}
    return result


def comparable(one: dict, two: dict) -> list[str]:
    """Why two arms must not be compared as a whole; empty if they may."""
    found = [] if one["tasks"] == two["tasks"] else ["not the same tasks equally often"]
    found += [] if one["started"] == two["started"] else [f"not equally many runs ({one['started']} and {two['started']})"]
    return found + ([] if all(a[k] for a in (one, two) for k in ("usd complete", "minutes complete")) else ["costs are missing: only known parts can be put side by side"])


def break_even(old: dict, new: dict, once: dict, hour: str) -> int | None:
    """After how many times the one-off effort is earned back, if an hour of a person is given this value; None: never."""
    def worth(x: dict) -> Fraction:
        return Fraction(x["usd"]) + Fraction(x["minutes"]) * Fraction(hour) / 60
    saved = worth(old) - worth(new)
    return math.ceil(worth(once) / saved) if saved > 0 else None


def made_once(events: list[dict]) -> list[dict]:
    """Effort that served several runs, with its full amount."""
    return [e for e in events if "+" in e["runs"] and not e["part_of"]]


def scenarios() -> dict:
    return json.loads((HOME / "scenarios.json").read_text())


def text(value: Fraction | None, digits: int = 2) -> str:
    return "-" if value is None else str((Decimal(value.numerator) / value.denominator).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP))
