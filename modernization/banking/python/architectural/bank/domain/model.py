"""Entities and value objects of the retail bank (docs/banking/REQUIREMENTS.md section 1)."""
from dataclasses import dataclass, field
from decimal import Decimal

from .money import ZERO, cents, daily_interest

SAVINGS, CURRENT = "S", "C"
ACTIVE = "A"
INTEREST_SEQ = 999999  # history sequence of interest movements


@dataclass
class Customer:
    id: str
    status: str
    name: str
    address: list[str] = field(default_factory=lambda: ["", "", ""])


@dataclass
class Movement:
    """One line of account history: a posted amount and the balance after it."""
    date: str
    account: str
    seq: int
    kind: str           # DEP WDL XFO XFI FEE INT ODI
    amount: Decimal
    balance: Decimal
    reference: str      # transaction id, or INTEREST
    text: str
    leg: str            # 1 main, 2 transfer credit / ODI, 3 fee

    @property
    def is_interest(self) -> bool:
        return self.seq == INTEREST_SEQ


@dataclass
class Account:
    no: str
    customer: str
    type: str
    status: str
    balance: Decimal
    overdraft_limit: Decimal
    credit_rate: Decimal
    overdraft_rate: Decimal
    accrued_credit: Decimal = ZERO
    accrued_debit: Decimal = ZERO
    statement_opening: Decimal = ZERO
    last_activity: str = ""
    fee_date: str = ""

    @property
    def active(self) -> bool:
        return self.status == ACTIVE

    def available(self) -> Decimal:
        """Funds a debit may use: savings never overdraw (BR-P03)."""
        return self.balance if self.type == SAVINGS else self.balance + self.overdraft_limit

    def move(self, amount: Decimal, date: str) -> None:
        self.balance += amount
        self.last_activity = date

    def accrue(self) -> bool:
        """BR-I01/I02: one day of interest on the positive savings or negative current balance."""
        if self.type == SAVINGS and self.balance > 0:
            self.accrued_credit += daily_interest(self.balance, self.credit_rate)
            return True
        if self.type == CURRENT and self.balance < 0:
            self.accrued_debit += daily_interest(-self.balance, self.overdraft_rate)
            return True
        return False

    def capitalise(self) -> tuple[Decimal, Decimal, Decimal]:
        """BR-I03 at month end: (credit, debit, discarded remainder); accruals restart at zero."""
        credit, debit = cents(self.accrued_credit), cents(self.accrued_debit)
        remainder = self.accrued_credit - credit + self.accrued_debit - debit
        self.balance += credit - debit
        self.accrued_credit = self.accrued_debit = ZERO
        return credit, debit, remainder


@dataclass
class Request:
    """A transaction card as entered (80 columns), its input sequence and its outcome."""
    card: str
    seq: int
    duplicate: bool = False
    reason: str = ""

    def columns(self, start: int, end: int) -> str:
        return self.card[start:end]

    id = property(lambda self: self.columns(0, 12))
    date = property(lambda self: self.columns(12, 20))
    type = property(lambda self: self.columns(20, 23))
    account = property(lambda self: self.columns(23, 33))
    to_account = property(lambda self: self.columns(33, 43))
    amount_text = property(lambda self: self.columns(43, 54))
    channel = property(lambda self: self.columns(54, 56))
    text = property(lambda self: self.columns(56, 80))

    @property
    def amount(self) -> Decimal:
        t = self.amount_text
        return Decimal(t) / 100 if t.isascii() and t.isdigit() else ZERO


@dataclass
class Controls:
    """Control totals a job hands to reconciliation (BR-R02/R03)."""
    job: str
    date: str
    counts: list[int]
    amounts: list[Decimal]
    remainder: Decimal = ZERO


@dataclass
class DayState:
    """Operations state (SYSCTL): last completed business date, day in progress (blank = none), its stage (BR-O05)
    and the marks of its checks (BR-O06)."""
    last_completed: str = ""
    in_progress: str = ""
    stage: str = ""
    reconciled: str = ""    # Y: BKREC passed
    statements: str = ""    # S: BKSTM started, Y: passed
    exceptions: str = ""    # Y: BKEXC printed
