"""Business rules as pure functions (BR-xxx ids from docs/banking/REQUIREMENTS.md)."""
import calendar
from decimal import ROUND_HALF_UP, Decimal, localcontext

from domain import Account, SysCtl, Transaction, ebcdic, numeric

FEE = Decimal("25.00")
MAX_AMOUNT = Decimal("50000.00")
MAX_ATM_WITHDRAWAL = Decimal("1000.00")
TYPES = ("DEP", "WDL", "XFR")
CHANNELS = ("BR", "AT", "ON")
REASON_TEXT = {
    "V01": "TRANSACTION ID BLANK", "V02": "WRONG OR INVALID DATE", "V03": "INVALID TYPE",
    "V04": "INVALID ACCOUNT", "V05": "INVALID TO-ACCOUNT", "V06": "INVALID AMOUNT",
    "V07": "INVALID CHANNEL OR LIMIT", "V08": "DUPLICATE TRANSACTION ID", "P01": "ACCOUNT NOT FOUND",
    "P02": "ACCOUNT NOT ACTIVE", "P03": "INSUFFICIENT FUNDS",
}


def business_date(date: str) -> tuple[bool, bool]:
    """(valid, month end) of a run date YYYYMMDD."""
    if len(date) != 8 or not numeric(date):
        return False, False
    year, month, day = int(date[:4]), int(date[4:6]), int(date[6:])
    if not 1 <= month <= 12 or day < 1:
        return False, False
    last = calendar.monthrange(year, month)[1] if year else (29 if month == 2 else calendar.monthrange(2001, month)[1])
    return day <= last, day == last


STAGE_NEEDED = {"POST": "OPENED", "INTEREST": "POSTED"}  # BR-O05
NO_SYSCTL = "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND"


def day_complete(date: str, ctl: SysCtl) -> bool:
    """BR-O06: interest done, reconciled, exceptions printed and, at month end, statements passed."""
    checks = [ctl.reconciled, ctl.exceptions] + ([ctl.statements] if business_date(date)[1] else [])
    return ctl.stage == "INTDONE" and all(c == "Y" for c in checks)


def month_due(last: str) -> str:
    """BR-O07: month YYYYMM of the next day: the month of the last completed date or, after its end, the next one."""
    year, month = int(last[:4]), int(last[4:6])
    if business_date(last)[1]:
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return f"{year:04d}{month:02d}"


def operations_refusal(function: str, date: str, ctl: SysCtl) -> str:
    """BR-O02..O07 guards: empty string when allowed, else the reason."""
    if not ctl.last.strip():
        return NO_SYSCTL
    if function in ("VALIDATE", "BACKUP"):
        if ctl.open.strip():
            return "A DAY IS IN PROGRESS: RESTART OR COMMIT IT"
        if ebcdic(date) <= ebcdic(ctl.last):
            return "NOT AFTER LAST COMPLETED DATE"
        if ctl.last != "00000000" and date[:6] != month_due(ctl.last):
            return "A MONTH END WOULD BE SKIPPED: SEE BR-O07"
        return ""
    if function == "RELOAD":
        return ""
    if not ctl.open.strip() or ctl.open != date:
        return "DATE IS NOT THE DAY IN PROGRESS"
    if function == "RESTART":
        return ""
    if function in STAGE_NEEDED:
        return "" if ctl.stage == STAGE_NEEDED[function] else "OUT OF ORDER OR ALREADY RUN: SEE BR-O05"
    if function == "COMMIT":
        return "" if day_complete(date, ctl) else "DAY IS NOT COMPLETE: SEE BR-O06"
    if function == "STATEMNT":
        allowed = business_date(date)[1] and ctl.stage == "INTDONE" and not ctl.statements.strip()
        return "" if allowed else "NOT MONTH END, EARLY OR ALREADY RUN: BR-O06"
    if function in ("RECON", "RECONOK", "EXCEPTOK"):
        return "" if ctl.stage == "INTDONE" else "INTEREST NOT DONE"
    return "UNKNOWN FUNCTION"


def validation_reason(t: Transaction, date: str) -> str:
    """BR-V01..V07: the first failing rule's reason code, empty when valid."""
    if not t.id.strip():
        return "V01"
    if not numeric(t.date) or t.date != date:
        return "V02"
    if t.type not in TYPES:
        return "V03"
    if not numeric(t.account) or int(t.account) == 0:
        return "V04"
    if t.type == "XFR":
        if not numeric(t.to_account) or int(t.to_account) == 0 or t.to_account == t.account:
            return "V05"
    elif t.to_account.strip():
        return "V05"
    if not numeric(t.amount_text) or t.amount == 0 or t.amount > MAX_AMOUNT:
        return "V06"
    if t.channel not in CHANNELS or (t.channel == "AT" and t.type == "WDL" and t.amount > MAX_ATM_WITHDRAWAL):
        return "V07"
    return ""


def mark_duplicates(transactions: list[Transaction]) -> None:
    """BR-V08: every later occurrence of a transaction id is a duplicate."""
    seen = set()
    for t in transactions:
        t.dup = t.id in seen
        seen.add(t.id)


def available(a: Account) -> Decimal:
    """BR-P03: funds a debit may use; savings accounts have no overdraft limit."""
    return a.balance if a.type == "S" else a.balance + a.od_limit


def posting_reason(t: Transaction, main: Account | None, to: Account | None) -> str:
    """BR-P01..P04: both accounts of a transfer are checked before either is updated."""
    if main is None or (t.type == "XFR" and to is None):
        return "P01"
    if main.status != "A" or (t.type == "XFR" and to.status != "A"):
        return "P02"
    if t.type != "DEP" and t.amount > available(main):
        return "P03"
    return ""


def overdraft_fee(account: Account, old_balance: Decimal, date: str) -> Decimal:
    """BR-P05: a debit that takes a current account from >= 0 to < 0 costs 25.00, once per day."""
    if account.type == "C" and old_balance >= 0 > account.balance and account.fee_date != date:
        return FEE
    return Decimal(0)


def daily_accrual(amount: Decimal, rate: Decimal) -> Decimal:
    """R1: round_half_up(amount x rate / 365, 6 decimals), exact before rounding."""
    with localcontext() as ctx:
        ctx.prec = 50
        return (amount * rate / 365).quantize(Decimal("0.000001"), ROUND_HALF_UP)


def apply_interest(a: Account, month_end: bool) -> tuple[Decimal, Decimal, Decimal, bool]:
    """BR-I01..I03 on one account: (credit interest, debit interest, discarded remainder, accrued today)."""
    zero = Decimal(0)
    if a.status != "A":
        return zero, zero, zero, False
    accrued = False
    if a.type == "S" and a.balance > 0:
        a.acc_cr += daily_accrual(a.balance, a.cr_rate)
        accrued = True
    if a.type == "C" and a.balance < 0:
        a.acc_dr += daily_accrual(-a.balance, a.od_rate)
        accrued = True
    if not month_end:
        return zero, zero, zero, accrued
    credit = a.acc_cr.quantize(Decimal("0.01"), ROUND_HALF_UP)  # R2
    debit = a.acc_dr.quantize(Decimal("0.01"), ROUND_HALF_UP)
    remainder = a.acc_cr - credit + a.acc_dr - debit
    a.balance += credit - debit
    a.acc_cr = a.acc_dr = zero
    return credit, debit, remainder, accrued
