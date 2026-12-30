"""Banking entities (docs/banking/REQUIREMENTS.md section 1) and the 80-byte input cards (section 3)."""
from dataclasses import dataclass, field
from decimal import Decimal

DIGITS = set("0123456789")


def numeric(text: str) -> bool:
    """COBOL class test NUMERIC on an alphanumeric field: every character a digit."""
    return bool(text) and set(text) <= DIGITS


def ebcdic(text: str) -> bytes:
    """Sort key in the mainframe collating sequence (letters before digits)."""
    return text.encode("cp037")


def card(line: str) -> str:
    return line[:80].ljust(80)


@dataclass
class Account:
    no: str
    cust: str
    type: str
    status: str
    balance: Decimal
    od_limit: Decimal
    cr_rate: Decimal
    od_rate: Decimal
    acc_cr: Decimal
    acc_dr: Decimal
    stmt_open: Decimal
    last_act: str
    fee_date: str = ""


@dataclass
class Customer:
    id: str
    status: str
    name: str
    address: list[str] = field(default_factory=lambda: ["", "", ""])


@dataclass
class Transaction:
    """One input card with its input sequence number, duplicate mark and reject reason."""
    card: str
    seq: int
    dup: bool = False
    reason: str = ""

    @property
    def id(self) -> str:
        return self.card[0:12]

    @property
    def date(self) -> str:
        return self.card[12:20]

    @property
    def type(self) -> str:
        return self.card[20:23]

    @property
    def account(self) -> str:
        return self.card[23:33]

    @property
    def to_account(self) -> str:
        return self.card[33:43]

    @property
    def amount_text(self) -> str:
        return self.card[43:54]

    @property
    def amount(self) -> Decimal:
        return Decimal(self.amount_text) / 100 if numeric(self.amount_text) else Decimal(0)

    @property
    def channel(self) -> str:
        return self.card[54:56]

    @property
    def text(self) -> str:
        return self.card[56:80]


@dataclass
class Entry:
    """One posted movement (history record)."""
    date: str
    account: str
    seq: int
    type: str
    amount: Decimal
    balance: Decimal
    tran_id: str
    text: str
    leg: str


@dataclass
class Control:
    """Control totals a job leaves for reconciliation."""
    job: str
    date: str
    counts: list[int]
    amounts: list[Decimal]
    remainder: Decimal = Decimal(0)


@dataclass
class SysCtl:
    """Operations state: last completed business date and the day in progress (blank: none) with its stage (BR-O05)
    and the marks of its checks (BR-O06)."""
    last: str = ""
    open: str = ""
    stage: str = ""
    reconciled: str = ""  # Y: BKREC passed
    statements: str = ""  # S: BKSTM started, Y: passed
    exceptions: str = ""  # Y: BKEXC printed
