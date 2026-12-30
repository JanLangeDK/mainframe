"""Business policies (BR-xxx in docs/banking/REQUIREMENTS.md) as small, ordered rule sets."""
from collections.abc import Callable
from decimal import Decimal

from . import collation
from .model import CURRENT, Account, DayState, Request
from .money import ZERO

FEE = Decimal("25.00")
MAX_AMOUNT = Decimal("50000.00")
MAX_ATM_WITHDRAWAL = Decimal("1000.00")
TYPES, CHANNELS = ("DEP", "WDL", "XFR"), ("BR", "AT", "ON")
REASONS = {
    "V01": "TRANSACTION ID BLANK", "V02": "WRONG OR INVALID DATE", "V03": "INVALID TYPE",
    "V04": "INVALID ACCOUNT", "V05": "INVALID TO-ACCOUNT", "V06": "INVALID AMOUNT",
    "V07": "INVALID CHANNEL OR LIMIT", "V08": "DUPLICATE TRANSACTION ID", "P01": "ACCOUNT NOT FOUND",
    "P02": "ACCOUNT NOT ACTIVE", "P03": "INSUFFICIENT FUNDS",
}


def reason_text(code: str) -> str:
    return REASONS.get(code, "UNKNOWN REASON")


def digits(text: str) -> bool:
    return text.isascii() and text.isdigit()


def account_number(text: str) -> bool:
    return digits(text) and int(text) != 0


# ---------- validation (BR-V01..V08): first failing rule wins ----------
def _to_account_ok(r: Request) -> bool:
    if r.type == "XFR":
        return account_number(r.to_account) and r.to_account != r.account
    return not r.to_account.strip()


VALIDATION: list[tuple[str, Callable[[Request, str], bool]]] = [
    ("V01", lambda r, d: bool(r.id.strip())),
    ("V02", lambda r, d: digits(r.date) and r.date == d),
    ("V03", lambda r, d: r.type in TYPES),
    ("V04", lambda r, d: account_number(r.account)),
    ("V05", lambda r, d: _to_account_ok(r)),
    ("V06", lambda r, d: digits(r.amount_text) and 0 < r.amount <= MAX_AMOUNT),
    ("V07", lambda r, d: r.channel in CHANNELS
     and not (r.channel == "AT" and r.type == "WDL" and r.amount > MAX_ATM_WITHDRAWAL)),
]


def validate(requests: list[Request], date: str) -> None:
    """Set each request's reason; repeats of an id are V08 unless an earlier rule failed."""
    seen: set[str] = set()
    for r in requests:
        r.duplicate = r.id in seen
        seen.add(r.id)
        r.reason = next((code for code, ok in VALIDATION if not ok(r, date)), "V08" if r.duplicate else "")


# ---------- posting (BR-P01..P05) ----------
def posting_refusal(r: Request, main: Account | None, to: Account | None) -> str:
    """Both accounts of a transfer are checked before anything is updated (BR-P04)."""
    transfer = r.type == "XFR"
    if main is None or (transfer and to is None):
        return "P01"
    if not main.active or (transfer and not to.active):
        return "P02"
    if r.type != "DEP" and r.amount > main.available():
        return "P03"
    return ""


def overdraft_fee(account: Account, balance_before: Decimal, date: str) -> Decimal:
    """BR-P05: a current account crossing from >= 0 to < 0 pays 25.00, at most once per day."""
    crossed = balance_before >= 0 > account.balance
    return FEE if account.type == CURRENT and crossed and account.fee_date != date else ZERO


# ---------- operations (BR-O02, BR-O03, BR-O05) ----------
STAGE_NEEDED = {"POST": "OPENED", "INTEREST": "POSTED"}


def day_refusal(action: str, date: str, state: DayState) -> str:
    """Empty when the action is allowed on this date, else the operator message."""
    if not state.last_completed.strip():
        return "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND"
    if action in ("VALIDATE", "OPEN"):
        if state.in_progress.strip():
            return "A DAY IS IN PROGRESS: RESTART OR COMMIT IT"
        if collation.key(date) <= collation.key(state.last_completed):
            return "NOT AFTER LAST COMPLETED DATE"
        return ""
    if action in ("RESTART", "COMMIT"):
        return "" if state.in_progress == date else "DATE IS NOT THE DAY IN PROGRESS"
    if action in STAGE_NEEDED:
        if state.in_progress != date:
            return "DATE IS NOT THE DAY IN PROGRESS"
        return "" if state.stage == STAGE_NEEDED[action] else "OUT OF ORDER OR ALREADY RUN: SEE BR-O05"
    return "UNKNOWN FUNCTION"
