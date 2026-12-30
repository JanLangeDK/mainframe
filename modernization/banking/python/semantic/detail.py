"""Detail checks of the reconciliation: every account (BR-R05) and every transaction (BR-R06) by itself.

Expected movements come from the validated input and the posting rejects only, never from history or master.
"""
from collections import defaultdict, deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from decimal import Decimal
from typing import NamedTuple

import rules
from domain import Account, Entry, Transaction, ebcdic

INTEREST_SEQ = 999999


@dataclass
class Expected:
    """A movement that should exist; type REJ = rejected by posting, ERR = a reject that is no valid transaction."""
    account: str
    seq: int
    leg: str
    type: str
    amount: Decimal
    tran_id: str
    reason: str = ""


class AccountError(NamedTuple):
    account: str
    expected: Decimal
    found: Decimal


class MovementError(NamedTuple):
    kind: str  # MISSING EXTRA DIFFERS REJECT
    account: str
    seq: int
    tran_id: str


@dataclass
class Findings:
    accounts: list[AccountError] = field(default_factory=list)
    movements: list[MovementError] = field(default_factory=list)


def expected_legs(t: Transaction) -> Iterator[Expected]:
    """The movements of a posted transaction, without the fee."""
    if t.type == "DEP":
        yield Expected(t.account, t.seq, "1", "DEP", t.amount, t.id)
        return
    yield Expected(t.account, t.seq, "1", "XFO" if t.type == "XFR" else t.type, -t.amount, t.id)
    if t.type == "XFR":
        yield Expected(t.to_account, t.seq, "2", "XFI", t.amount, t.id)


def expected_movements(valid: list[Transaction], rejects: list[Transaction]) -> Iterator[Expected]:
    """Every valid transaction is either rejected (same sequence and card) or has its legs. Rejects come first."""
    valid_keys, rejected_keys = {(t.seq, t.card) for t in valid}, {(t.seq, t.card) for t in rejects}
    for t in rejects:
        kind = "REJ" if (t.seq, t.card) in valid_keys else "ERR"
        yield Expected(t.account, t.seq, "1", kind, -t.amount, t.id, t.reason)
    for t in valid:
        if (t.seq, t.card) not in rejected_keys:
            yield from expected_legs(t)


def by_account(records: Iterable[Expected] | Iterable[Entry]) -> dict[str, deque]:
    """Account -> its records in sequence and leg order."""
    groups = defaultdict(deque)
    for r in sorted(records, key=lambda r: (r.seq, r.leg)):
        groups[r.account].append(r)
    return groups


class AccountCheck:
    """Follows one account from the backup through its expected movements, fee and interest."""

    def __init__(self, account: Account, history: deque[Entry], date: str, errors: list[MovementError]):
        self.account, self.history, self.date, self.errors = account, history, date, errors

    def apply(self, want: Expected) -> None:
        if want.type in ("REJ", "ERR"):
            self.check_reject(want)
            return
        old = self.account.balance
        self.match(want)
        fee = rules.overdraft_fee(self.account, old, self.date) if want.amount < 0 else Decimal(0)
        if fee:
            self.account.fee_date = self.date
            self.match(Expected(want.account, want.seq, "3", "FEE", -fee, want.tran_id))

    def check_reject(self, want: Expected) -> None:
        available = want.reason == "P03" and -want.amount <= rules.available(self.account)
        if want.type == "ERR" or available:
            self.errors.append(MovementError("REJECT", want.account, want.seq, want.tran_id))

    def interest(self) -> None:
        """BR-I01..I03: the accruals, and at month end the two movements."""
        a = self.account
        old = a.balance
        credit, debit, _, _ = rules.apply_interest(a, rules.business_date(self.date)[1])
        a.balance = old
        if credit:
            self.match(Expected(a.no, INTEREST_SEQ, "1", "INT", credit, "INTEREST"))
        if debit:
            self.match(Expected(a.no, INTEREST_SEQ, "2", "ODI", -debit, "INTEREST"))

    def match(self, want: Expected) -> None:
        """Apply the movement and find it in the history; what stands before it there does not belong."""
        self.account.balance += want.amount
        key = (want.seq, want.leg)
        while self.history and (self.history[0].seq, self.history[0].leg) < key:
            self.errors.append(extra(self.history.popleft()))
        if not self.history or (self.history[0].seq, self.history[0].leg) != key:
            self.errors.append(MovementError("MISSING", want.account, want.seq, want.tran_id))
        elif not self.same(self.history.popleft(), want):
            self.errors.append(MovementError("DIFFERS", want.account, want.seq, want.tran_id))

    def same(self, e: Entry, want: Expected) -> bool:
        return (e.date, e.type, e.amount, e.tran_id, e.balance) == (
            self.date, want.type, want.amount, want.tran_id, self.account.balance)


def extra(e: Entry) -> MovementError:
    return MovementError("EXTRA", e.account, e.seq, e.tran_id)


def unknown_account(no: str, back: Account | None, mast: Account | None, wanted: deque[Expected],
                    found: Findings) -> None:
    """In only one of backup and master: an error. In neither: only P01 rejects are right."""
    if back or mast:
        found.accounts.append(AccountError(no, back.balance if back else Decimal(0),
                                           mast.balance if mast else Decimal(0)))
    found.movements += [MovementError("MISSING", w.account, w.seq, w.tran_id) for w in wanted
                        if (w.type, w.reason) != ("REJ", "P01")]


def known_account(back: Account, mast: Account, wanted: deque[Expected], history: deque[Entry], date: str,
                  found: Findings) -> None:
    check = AccountCheck(back, history, date, found.movements)
    for want in wanted:
        check.apply(want)
    check.interest()
    if (back.balance, back.acc_cr, back.acc_dr) != (mast.balance, mast.acc_cr, mast.acc_dr):
        found.accounts.append(AccountError(back.no, back.balance, mast.balance))


def check_details(date: str, backup: list[Account], masters: dict[str, Account], valid: list[Transaction],
                  rejects: list[Transaction], hist: list[Entry]) -> Findings:
    """Errors in account, then sequence order. The backup accounts are changed to what they should be."""
    found, before = Findings(), {a.no: a for a in backup}
    wanted, history = by_account(expected_movements(valid, rejects)), by_account(hist)
    for no in sorted(before.keys() | masters.keys() | wanted.keys() | history.keys(), key=ebcdic):
        back, mast = before.get(no), masters.get(no)
        if back and mast:
            known_account(back, mast, wanted[no], history[no], date, found)
        else:
            unknown_account(no, back, mast, wanted[no], found)
        found.movements += map(extra, history[no])
    return found
