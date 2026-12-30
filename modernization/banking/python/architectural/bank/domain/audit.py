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

UNKNOWN_ACCOUNT, NO_FUNDS = "P01", "P03"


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
    """A request that posting rejected; stray when it is no valid request of the day."""
    account: str
    seq: int
    reason: str
    amount: Decimal
    reference: str
    stray: bool
    leg: str = "1"


@dataclass(frozen=True)
class AccountError:
    account: str
    expected: Decimal
    found: Decimal


@dataclass(frozen=True)
class MovementError:
    kind: str           # MISSING EXTRA DIFFERS REJECT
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
def legs(r: Request) -> Iterator[Expectation]:
    """The movements of a posted request; a fee depends on the balance and comes later."""
    if r.type == "DEP":
        yield Expectation(r.account, r.seq, "1", "DEP", r.amount, r.id)
    elif r.type == "WDL":
        yield Expectation(r.account, r.seq, "1", "WDL", -r.amount, r.id)
    else:
        yield Expectation(r.account, r.seq, "1", "XFO", -r.amount, r.id)
        yield Expectation(r.to_account, r.seq, "2", "XFI", r.amount, r.id)


def expectations(valid: list[Request], rejected: list[Request]) -> Iterator[Expectation | Refusal]:
    """Every valid request is either rejected (same sequence and card) or has its legs. Refusals come first."""
    valid_keys, rejected_keys = {(r.seq, r.card) for r in valid}, {(r.seq, r.card) for r in rejected}
    for r in rejected:
        yield Refusal(r.account, r.seq, r.reason, r.amount, r.id, stray=(r.seq, r.card) not in valid_keys)
    for r in valid:
        if (r.seq, r.card) not in rejected_keys:
            yield from legs(r)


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
        self.expect(step)
        if step.amount < 0:
            self.expect_fee(step, before)

    def check_refusal(self, r: Refusal) -> None:
        """P01 and P02 may concern the other account of a transfer: not checked."""
        if r.stray or (r.reason == NO_FUNDS and r.amount <= self.account.available()):
            self.findings.movement("REJECT", r)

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

    def expect(self, e: Expectation) -> None:
        """Apply the movement and find it in the history; what stands before it there does not belong."""
        self.account.balance += e.amount
        while self.history and self.place() < e.place:
            self.findings.movement("EXTRA", self.history.popleft())
        if not self.history or self.place() != e.place:
            self.findings.movement("MISSING", e)
        elif not self.confirms(self.history.popleft(), e):
            self.findings.movement("DIFFERS", e)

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
        if not isinstance(step, Refusal) or step.stray or step.reason != UNKNOWN_ACCOUNT:
            findings.movement("MISSING", step)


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
