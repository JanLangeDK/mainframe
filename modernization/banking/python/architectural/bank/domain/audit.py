"""Audit of a day (BR-R05, BR-R06): follow every account from backup to master through the movements that the valid
requests should have caused. Expectations never come from history or master."""
from collections import defaultdict, deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from decimal import Decimal

from . import collation, policies
from .calendar import BusinessDate
from .model import INTEREST_SEQ, Account, Movement, Request
from .money import ZERO

UNKNOWN_ACCOUNT, NOT_ACTIVE, NO_FUNDS = "P01", "P02", "P03"


@dataclass(frozen=True)
class Expectation:
    """A movement that should exist."""
    account: str
    seq: int
    leg: str
    kind: str
    amount: Decimal
    reference: str

    @property
    def place(self) -> tuple[int, str]:
        return self.seq, self.leg


@dataclass(frozen=True)
class Refusal:
    """A request that posting rejected; stray when it is no valid request of the day, or a second copy."""
    account: str
    seq: int
    reason: str
    amount: Decimal
    reference: str
    stray: bool
    single: bool        # it concerns this account only

    @property
    def leg(self) -> str:
        """A stray one comes before a movement of the same account."""
        return "0" if self.stray else "1"


@dataclass(frozen=True)
class AccountError:
    account: str
    expected: Decimal
    found: Decimal


@dataclass(frozen=True)
class MovementError:
    kind: str           # MISSING EXTRA DIFFERS REJECT RULE
    account: str
    seq: int
    reference: str


@dataclass
class Findings:
    accounts: list[AccountError] = field(default_factory=list)
    movements: list[MovementError] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.accounts and not self.movements

    def movement(self, kind: str, at: Expectation | Refusal | Movement) -> None:
        self.movements.append(MovementError(kind, at.account, at.seq, at.reference))


# ---------- what should have happened ----------
def main_amount(r: Request) -> Decimal:
    return r.amount if r.type == "DEP" else -r.amount


def refusal(r: Request, stray: bool) -> Refusal:
    return Refusal(r.account, r.seq, r.reason, main_amount(r), r.id, stray, single=r.type != "XFR")


def legs(r: Request) -> Iterator[Expectation]:
    """The movements of a posted request; a fee depends on the balance and comes later."""
    yield Expectation(r.account, r.seq, "1", "XFO" if r.type == "XFR" else r.type, main_amount(r), r.id)
    if r.type == "XFR":
        yield Expectation(r.to_account, r.seq, "2", "XFI", r.amount, r.id)


def expectations(valid: list[Request], rejected: list[Request]) -> Iterator[Expectation | Refusal]:
    """Merge by sequence, one to one: a valid request is either rejected (same card) or has its legs."""
    waiting = deque(rejected)
    for r in valid:
        while waiting and (waiting[0].seq < r.seq or waiting[0].seq == r.seq and waiting[0].card != r.card):
            yield refusal(waiting.popleft(), stray=True)
        if waiting and waiting[0].seq == r.seq:
            yield refusal(waiting.popleft(), stray=False)
        else:
            yield from legs(r)
    for r in waiting:
        yield refusal(r, stray=True)


def by_account(records: Iterable) -> dict[str, deque]:
    """Account -> its records in sequence and leg order."""
    groups = defaultdict(deque)
    for r in sorted(records, key=lambda r: (r.seq, r.leg)):
        groups[r.account].append(r)
    return groups


# ---------- one account ----------
class AccountTrail:
    """The account as it should be, starting with its backup, next to the history found for it."""

    def __init__(self, account: Account, history: deque[Movement], day: BusinessDate, findings: Findings):
        self.account, self.history, self.day, self.findings = account, history, day, findings

    def follow(self, step: Expectation | Refusal) -> None:
        if isinstance(step, Refusal):
            self.check_refusal(step)
            return
        before = self.account.balance
        self.expect(step, allowed=self.account.active and self.has_funds(step.amount))
        if step.amount < 0:
            self.expect_fee(step, before)

    def check_refusal(self, r: Refusal) -> None:
        if r.stray or not self.justifies(r):
            self.findings.movement("REJECT", r)

    def has_funds(self, amount: Decimal) -> bool:
        """BR-P03; a credit needs no funds."""
        return amount >= 0 or -amount <= self.account.available()

    def justifies(self, r: Refusal) -> bool:
        """The reason holds for this account; P01 and P02 of a transfer may concern the other one: not checked."""
        if r.reason == UNKNOWN_ACCOUNT:
            return not r.single
        if r.reason == NOT_ACTIVE:
            return not r.single or not self.account.active
        return r.reason == NO_FUNDS and not self.has_funds(r.amount)

    def expect_fee(self, cause: Expectation, before: Decimal) -> None:
        fee = policies.overdraft_fee(self.account, before, self.day.text)
        if fee:
            self.account.fee_date = self.day.text
            self.expect(Expectation(cause.account, cause.seq, "3", "FEE", -fee, cause.reference))

    def expect_interest(self) -> None:
        if not self.account.active:
            return
        self.account.accrue()
        if not self.day.month_end:
            return
        before = self.account.balance
        credit, debit, _ = self.account.capitalise()
        self.account.balance = before           # the movements below change it
        if credit:
            self.expect(Expectation(self.account.no, INTEREST_SEQ, "1", "INT", credit, "INTEREST"))
        if debit:
            self.expect(Expectation(self.account.no, INTEREST_SEQ, "2", "ODI", -debit, "INTEREST"))

    def expect(self, e: Expectation, allowed: bool = True) -> None:
        """Apply the movement and find it in the history; what stands before it there does not belong.
        Not allowed: it was posted against BR-P02 or BR-P03."""
        self.account.balance += e.amount
        while self.history and self.place() < e.place:
            self.findings.movement("EXTRA", self.history.popleft())
        if not self.history or self.place() != e.place:
            self.findings.movement("MISSING", e)
        elif not self.confirms(self.history.popleft(), e):
            self.findings.movement("DIFFERS", e)
        elif not allowed:
            self.findings.movement("RULE", e)

    def place(self) -> tuple[int, str]:
        return self.history[0].seq, self.history[0].leg

    def confirms(self, m: Movement, e: Expectation) -> bool:
        return (m.date, m.kind, m.amount, m.reference, m.balance) == (
            self.day.text, e.kind, e.amount, e.reference, self.account.balance)

    def compare(self, master: Account) -> None:
        a = self.account
        if (a.balance, a.accrued_credit, a.accrued_debit) != (
                master.balance, master.accrued_credit, master.accrued_debit):
            self.findings.accounts.append(AccountError(a.no, a.balance, master.balance))


def unmatched_account(no: str, backup: Account | None, master: Account | None,
                      steps: deque[Expectation | Refusal], findings: Findings) -> None:
    """In only one of backup and master: an error. In neither: only P01 refusals are right."""
    if backup or master:
        findings.accounts.append(AccountError(no, backup.balance if backup else ZERO, master.balance if master else ZERO))
    for step in steps:
        if isinstance(step, Expectation):
            findings.movement("MISSING", step)
        elif step.stray or step.reason != UNKNOWN_ACCOUNT:
            findings.movement("REJECT", step)


def audit(date: str, backup: list[Account], masters: dict[str, Account], valid: list[Request], rejected: list[Request],
          movements: list[Movement]) -> Findings:
    """Errors in account, then sequence order. The backup accounts become what the masters should be."""
    findings, day, before = Findings(), BusinessDate(date), {a.no: a for a in backup}
    steps, history = by_account(expectations(valid, rejected)), by_account(movements)
    for no in sorted(before.keys() | masters.keys() | steps.keys() | history.keys(), key=collation.key):
        if no in before and no in masters:
            trail = AccountTrail(before[no], history[no], day, findings)
            for step in steps[no]:
                trail.follow(step)
            trail.expect_interest()
            trail.compare(masters[no])
        else:
            unmatched_account(no, before.get(no), masters.get(no), steps[no], findings)
        for m in history[no]:
            findings.movement("EXTRA", m)
    return findings
