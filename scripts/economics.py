"""What a way of working costs as a whole, without turning unknown into zero (improvement plan 39; evaluation/process/economics/README.md).

Usage: uv run scripts/economics.py control                  frozen files unchanged; sums as calculated by hand; each way to count wrongly is refused or named
       uv run scripts/economics.py report synthetic         the invented example
       uv run scripts/economics.py report measured          the paid runs of plans 23 and 30, with everything that was never recorded
       uv run scripts/economics.py scenario                 when a one-off effort would be earned back: HYPOTHETICAL numbers
       uv run scripts/economics.py freeze                   write the checksums
No model, no MVS, no bank, no cost. Exit: 0 ok | 2 a control failed
"""
import argparse
import json
import sys
from fractions import Fraction

from mflib import economics, jobs
from mflib.economics import text

LABEL = {"synthetic": "SYNTHETIC: invented numbers that show the calculation.", "measured": "RECORDED RUNS: cost is the estimate of the client, never a bill. It is the whole session, helpers and their orchestration included. Tasks have two versions (v1: plan 23, v2: plan 30), which were not made to be compared. Nobody recorded the time of people, preparation or infrastructure."}


def event(name: str, runs: str, category: str, amount: str, **more) -> dict:
    return {"id": name, "runs": runs, "category": category, "unit": economics.UNITS[category], "amount": amount, "kind": "measured" if amount else "unavailable", "part_of": "", "source": ""} | more


def hand_checks(runs: list[dict], events: list[dict]) -> list[tuple[str, bool]]:
    want = json.loads((economics.HOME / "synthetic/expected.json").read_text())
    got, checks = economics.totals(runs, events, want["needed"]), []
    for arm, values in want["arms"].items():
        for name, value in values.items():
            checks.append((f"{arm}: {name} {value if value != [] else 'nothing'}", got[arm][name] == (Fraction(value) if isinstance(value, str) else value)))
    checks.append(("arms with other tasks, other numbers of runs and missing costs: all three are said", len(economics.comparable(got["B"], got["C"])) == 3))
    dearer = economics.totals(runs, [*events, event("x", "r3", "rework", "9.00")], want["needed"])["B"]["usd"]
    hidden = economics.totals(runs, [*events, event("x", "r4", "rework", "")], want["needed"])["C"]
    checks.append(("an unknown amount in a category nobody asked for is named too", not hidden["usd complete"] and hidden["missing"] == ["r4 rework"]))
    checks.append(("effort made once is shown with its full amount", [e["amount"] for e in economics.made_once(events)] == ["1.00"]))
    full = {"usd complete": True, "minutes complete": True, "started": 3}
    checks.append(("the same tasks, but not equally often: said", bool(economics.comparable(full | {"tasks": ["P", "P", "Q"]}, full | {"tasks": ["P", "Q", "Q"]}))))
    checks.append(("the cost of a run that was stopped counts", dearer == got["B"]["usd"] + 9))
    return checks


def rule_checks() -> list[tuple[str, bool]]:
    runs = [{"run": r, "arm": "A", "task": "P", "outcome": o} for r, o in (("a", "right"), ("b", "wrong"), ("c", "right"))]
    def total(*events, needed=("review",)):
        return economics.totals(runs, list(events), needed)["A"]
    nothing, zero, null = total(), total(event("1", "a+b+c", "review", "0")), total(event("1", "a+b+c", "review", ""))
    checks = [("zero is an amount", zero["usd complete"] and zero["usd"] == 0), ("no entry is not zero", not nothing["usd complete"] and len(nothing["missing"]) == 3), ("unavailable is not zero", not null["usd complete"] and len(null["missing"]) == 3)]
    checks.append(("a shared amount is split without loss: 1.00 over three", total(event("1", "a+b+c", "review", "1.00"))["usd"] == 1))
    checks.append(("a part of another event is not added again", total(event("1", "a", "review", "2"), event("2", "a", "review", "1", part_of="1"))["usd"] == 2))
    checks.append(("a known and an unknown amount: a known part", (lambda t: t["usd"] == 2 and not t["usd complete"])(total(event("1", "a", "review", "2"), event("2", "a", "review", ""), event("3", "b+c", "review", "0")))))
    checks.append(("the time of people is never added to money", (lambda t: (t["usd"], t["minutes"]) == (0, 5))(total(event("1", "a", "people", "5")))))
    failed = economics.totals([{"run": "a", "arm": "A", "task": "P", "outcome": "wrong"}], [event("1", "a", "review", "1")], ("review",))["A"]
    checks.append(("no right run: no cost per right run", failed["usd per right run"] is None))
    wrong = {"the same event twice": [event("1", "a", "review", "1")] * 2, "the same cost under two names": [event("1", "a+b", "review", "1"), event("2", "b+a", "review", "1.0")], "an empty amount that is called measured": [event("1", "a", "review", "", kind="measured")], "an amount that is called unavailable": [event("1", "a", "review", "1", kind="unavailable")],
             "a negative amount": [event("1", "a", "review", "-1")], "words as an amount": [event("1", "a", "review", "much")], "an unknown run": [event("1", "z", "review", "1")], "the same run twice in a shared amount": [event("1", "a+a", "review", "1")],
             "money given in minutes": [event("1", "a", "review", "1", unit="minutes")], "a part of nothing": [event("1", "a", "review", "1", part_of="9")]}
    return checks + [(f"refused: {name}", bool(economics.problems(runs, events))) for name, events in wrong.items()]


def scenario_checks() -> list[tuple[str, bool]]:
    s = economics.scenarios()
    checks = [(f"scenario, hour worth {h}: earned back after {n}", economics.break_even(s["old"], s["new"], s["once"], h) == n) for h, n in s["expected_by_hand"].items()]
    return [*checks, ("scenario: a new way that costs more never pays", economics.break_even(s["new"], s["old"], s["once"], "60") is None), ("scenario: it is labelled as hypothetical", s["label"].startswith("HYPOTHETICAL"))]


def control() -> int:
    runs, events = economics.load(economics.HOME / "synthetic")
    checks = [("frozen files unchanged", json.loads(economics.FROZEN.read_text()) == economics.checksums()), *hand_checks(runs, events), *rule_checks(), *scenario_checks(),
              ("the recorded runs can be added up", not economics.problems(*economics.load(economics.HOME / "measured")))]
    for name, ok in checks:
        print("ok    " if ok else "FAILED", name)
    print(f"{sum(ok for _, ok in checks)} of {len(checks)} controls as they must be")
    return jobs.OK if all(ok for _, ok in checks) else jobs.FAILED


def report(name: str) -> int:
    runs, events = economics.load(economics.HOME / name)
    needed = json.loads((economics.HOME / "synthetic/expected.json").read_text())["needed"] if name == "synthetic" else economics.NEEDED
    arms = economics.totals(runs, events, needed)
    print(LABEL[name] + "\n")
    print("| Way of working | Started | Right | USD | USD per right run | Minutes of people | Elapsed minutes |\n|---|---|---|---|---|---|---|")
    for arm, a in arms.items():
        part = "" if a["usd complete"] else ", known part"
        people = text(a["minutes"], 0) + ("" if a["minutes complete"] else ", known part") if a["minutes"] or a["minutes complete"] else "unavailable"
        print(f"| {arm} | {a['started']} | {a['right']} | {text(a['usd'])}{part} | {text(a['usd per right run'])}{part} | {people} | {text(a['elapsed'], 1)} ({a['elapsed runs']} of {a['started']} runs) |")
    print()
    for arm, a in arms.items():
        lacking = {c: sum(m.endswith(" " + c) for m in a["missing"]) for c in sorted(economics.NEEDED)}
        print(f"{arm}: missing " + (", ".join(f"{c} ({n} of {a['started']} runs)" for c, n in lacking.items() if n) or "nothing"))
    print("\nkinds of the amounts: " + "; ".join(f"{arm}: {', '.join(a['kinds'])}" for arm, a in arms.items()))
    print("made once for several runs: " + ("; ".join(f"{e['category']} {e['amount'] or 'unavailable'} {e['unit']} for {e['runs'].count('+') + 1} runs" for e in economics.made_once(events)) or "nothing") + "\n")
    names = list(arms)
    for one, two in zip(names, names[1:]):
        print(f"{one} against {two}: " + ("; ".join(economics.comparable(arms[one], arms[two])) or "may be compared as a whole"))
    return jobs.OK


def scenario() -> int:
    s = economics.scenarios()
    print(s["label"] + f"\n\nBefore: {s['old']['usd']} USD and {s['old']['minutes']} minutes each time. After: {s['new']['usd']} USD and {s['new']['minutes']} minutes. Once: {s['once']['usd']} USD and {s['once']['minutes']} minutes.\n")
    print("| If an hour were worth | earned back after |\n|---|---|")
    for hour in s["value_of_an_hour"]:
        n = economics.break_even(s["old"], s["new"], s["once"], hour)
        print(f"| {hour} USD | {'never' if n is None else f'{n} times'} |")
    return jobs.OK


def freeze() -> int:
    economics.FROZEN.write_text(json.dumps(economics.checksums(), indent=1) + "\n")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "report", "scenario", "freeze"])
    ap.add_argument("name", nargs="?", choices=LABEL, default="synthetic")
    a = ap.parse_args()
    return report(a.name) if a.action == "report" else {"control": control, "scenario": scenario, "freeze": freeze}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
