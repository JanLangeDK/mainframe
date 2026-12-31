"""Small model of the approved contract for running a day again (evaluation/blind/roles/restart/CONTRACT.md).

Written before the expected results were seen (the rules of version 2 before the cases for them), to check them and to show that wrong readings are caught. Not a bank.
"""
import copy
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal

FINISHED = ("posting finished", "interest started", "interest finished")


class Fault(Exception):
    """The step stops here, as the case asks for."""


def money(amount: Decimal) -> str:
    return f"{amount:.2f}"


def month_end(day: str) -> bool:
    d = date(int(day[:4]), int(day[4:6]), int(day[6:]))
    return (d + timedelta(days=1)).month != d.month


class Reference:
    def __init__(self, start: dict):
        self.fresh(start)
        self.last_closed = start.get("last_closed", "")

    def fresh(self, start: dict):
        self.accounts = {a: Decimal(b) for a, b in start.get("accounts", {}).items()}
        self.customers = set(start.get("customers", []))
        self.last_closed, self.day, self.progress = "", "", "none"
        self.damaged, self.point, self.validated = False, None, {}
        self.confirmations, self.history, self.rejected, self.permanent = set(), [], [], {}

    def see(self) -> dict:
        return copy.deepcopy({"balances": {a: money(b) for a, b in self.accounts.items()}, "customers": sorted(self.customers), "progress": self.progress,
                              "day": self.day, "last_closed": self.last_closed, "confirmations": sorted(self.confirmations), "history": self.history,
                              "permanent": self.permanent, "rejected": self.rejected})

    def do(self, step: dict):
        """accepted, refused or failed; for `post twice` a list of two."""
        name = step["do"].replace(" ", "_")
        if name == "post_twice":
            return [self.do({**step, "do": "post"}) for _ in range(2)]
        if self.damaged and name not in ("add", "damage") or not getattr(self, f"may_{name}", lambda s: True)(step):
            return "refused"
        try:
            getattr(self, name)(step)
        except Fault:
            return "failed"
        return "accepted"

    def may_validate(self, step):
        return not self.day and step["date"] > self.last_closed

    def validate(self, step):
        self.validated = {step["date"]: step.get("transactions", [])}

    may_open = may_validate

    def open(self, step):
        if step.get("fault"):
            raise Fault
        self.point = (dict(self.accounts), set(self.customers))
        self.day, self.progress = step["date"], "opened"
        self.confirmations, self.history, self.rejected = set(), [], []

    def in_progress(self, step):
        return bool(self.day) and step["date"] == self.day

    def may_post(self, step):
        return self.in_progress(step) and self.progress == "opened"

    def post(self, step):
        fault = step.get("fault", "")
        self.progress = "posting started"
        self.confirmations, self.history, self.rejected = set(), [], []
        if fault == "at start":
            raise Fault
        for number, t in enumerate(self.validated.get(self.day, []), 1):
            self.apply(t, fault, number)
            if fault == f"after {number}":
                raise Fault
        if fault == "finish":
            raise Fault
        self.progress = "posting finished"

    def apply(self, t, fault, number):
        amount = Decimal(t["amount"])
        parts = {"deposit": [(t["account"], amount)], "withdrawal": [(t["account"], -amount)],
                 "transfer": [(t["account"], -amount), (t.get("to"), amount)]}[t["type"]]
        if any(a not in self.accounts for a, _ in parts) or parts[0][1] < 0 and amount > self.accounts[parts[0][0]]:
            self.rejected.append(t["id"])
            return
        for account, change in parts:
            self.move(t["id"], account, change, fault)
            if fault == f"inside {number}":
                raise Fault

    def move(self, name, account, change, fault=""):
        if fault == f"account {account}":
            raise Fault
        self.accounts[account] += change
        self.history.append([name, account, money(change), money(self.accounts[account])])

    def may_interest(self, step):
        return self.in_progress(step) and self.progress == "posting finished"

    def interest(self, step):
        self.progress = "interest started"
        for number, (account, amount) in enumerate(step.get("amounts", {}).items(), 1):
            self.move("interest", account, Decimal(amount))
            if step.get("fault") == f"after {number}":
                raise Fault
        self.progress = "interest finished"

    def may_confirm(self, step):
        return self.progress == "interest finished" and (step["what"] != "statements" or month_end(self.day))

    def confirm(self, step):
        self.confirmations.add(step["what"])

    def may_restore(self, step):
        return self.in_progress(step) and (self.progress not in FINISHED or bool(step.get("confirmed")))

    def restore(self, step):
        self.progress, self.confirmations = "restore started", set()
        if step.get("fault"):
            raise Fault
        self.accounts, self.customers = dict(self.point[0]), set(self.point[1])
        self.progress = "opened"

    def may_close(self, step):
        needed = {"balance", "exceptions"} | ({"statements"} if self.day and month_end(self.day) else set())
        return self.in_progress(step) and self.progress == "interest finished" and needed <= self.confirmations

    def close(self, step):
        if step.get("fault"):
            raise Fault
        self.permanent[self.day], self.last_closed = self.history, self.day
        self.day, self.progress, self.point = "", "none", None
        self.confirmations, self.history, self.rejected = set(), [], []

    def may_load(self, step):
        return not self.day and bool(step.get("fresh"))

    def load(self, step):
        self.fresh(step)

    def add(self, step):
        self.accounts[step["account"]] = Decimal(step["amount"])
        self.customers.add(step["customer"])

    def damage(self, step):
        self.damaged, self.last_closed = True, ""


class KeepsAdded(Reference):
    """RS-10 read as in the old system: a restore puts records back but removes none."""
    def restore(self, step):
        accounts, customers = dict(self.accounts), set(self.customers)
        super().restore(step)
        self.accounts, self.customers = accounts | self.accounts, customers | self.customers


class RestoresAlways(Reference):
    """RS-08 read as in the old system: no confirmation asked."""
    def may_restore(self, step):
        return self.in_progress(step)


class LoadsAlways(Reference):
    """RS-20 read as in the old system: start data at any time, the record of the days stays."""
    def may_load(self, step):
        return True

    def load(self, step):
        self.accounts, self.customers = {a: Decimal(b) for a, b in step["accounts"].items()}, set(step["customers"])


class DirectUnchecked(Reference):
    """RS-23 read as in the old system: the check stands in front of the posting only."""
    def may_post(self, step):
        return bool(step.get("direct")) or super().may_post(step)


class SkipsAccount(Reference):
    """RS-05 read as: finish the others and report the one that failed."""
    def move(self, name, account, change, fault=""):
        if fault != f"account {account}":
            super().move(name, account, change, fault)


class Resumes(Reference):
    """RS-04 read as: after an interruption posting may simply be started again."""
    def may_post(self, step):
        return self.in_progress(step) and self.progress in ("opened", "posting started")


class ClosesFirst(Reference):
    """RS-19 read as in the old system: the closing is recorded before the history is safe."""
    def close(self, step):
        day = self.day
        super().close({**step, "fault": None if step.get("fault") == "history" else step.get("fault")})
        if step.get("fault"):
            del self.permanent[day]
            raise Fault


class HistoryFirst(Reference):
    """RS-19 read as: save the history first; if the closing fails then, the history stays."""
    def close(self, step):
        if step.get("fault") == "after history":
            self.permanent[self.day] = list(self.history)
        super().close(step)


class ConfirmsEarly(Reference):
    """RS-17 read as: a confirmation may be given at any time of the day and is kept."""
    def may_confirm(self, step):
        return bool(self.day)

    def interest(self, step):
        kept = set(self.confirmations)
        super().interest(step)
        self.confirmations |= kept


class InterestAgain(Reference):
    """RS-05 read as: interest at any time after posting has finished."""
    def may_interest(self, step):
        return self.in_progress(step) and self.progress in FINISHED


class ClosesAnyDate(Reference):
    """RS-17 read as: closing means the day in progress, whatever date is given."""
    def may_close(self, step):
        return super().may_close({**step, "date": self.day})


class OnlyDay31(Reference):
    """RS-17 read as: a month ends on day 31."""
    def may_close(self, step):
        return super().may_close(step) or self.in_progress(step) and self.day[6:] != "31" and self.progress == "interest finished" and {"balance", "exceptions"} <= self.confirmations


class AsksAgain(Reference):
    """RS-08 read as: once posting had finished, every restore needs the confirmation, also after one that failed."""
    asked = False

    def may_restore(self, step):
        self.asked = self.asked and self.progress == "restore started" or self.progress in FINISHED
        return self.in_progress(step) and (not self.asked or bool(step.get("confirmed")))


WRONG = [KeepsAdded, RestoresAlways, LoadsAlways, DirectUnchecked, SkipsAccount, Resumes, ClosesFirst, HistoryFirst, ConfirmsEarly, InterestAgain, ClosesAnyDate, OnlyDay31, AsksAgain]


def differences(case: dict, bank) -> list[str]:
    """What a bank shows otherwise than the case expects. A refusal must leave everything as it was."""
    system, found = bank(case["start"]), []
    for number, step in enumerate(case["steps"], 1):
        before = system.see()
        result = system.do(step)
        seen = system.see() | {"result": result}
        for field, wanted in step.get("expect", {}).items():
            same = Counter(wanted) == Counter(seen[field]) if field in ("customers", "confirmations") else wanted == seen[field]
            if not same:
                found.append(f"{case['id']} step {number} {step['do']}: {field} expected {wanted}, seen {seen[field]}")
        if result == "refused" and system.see() != before:
            found.append(f"{case['id']} step {number} {step['do']}: refused, but something changed")
    return found
