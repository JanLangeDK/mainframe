"""BKIRULE: daily interest accrual (R1) and month-end capitalisation (R2) of one account, in place."""
from decimal import Decimal, localcontext

from cobol import rounded, truncated


def call(acct, month_end: str) -> tuple[Decimal, Decimal, Decimal, str]:
    """(LK-INT, LK-ODI, LK-REMAINDER, LK-ACCRUED)."""
    lk_int = lk_odi = remainder = Decimal(0)
    accrued = "N"
    if acct["AC-STATUS"] != "A":
        return lk_int, lk_odi, remainder, accrued
    if acct["AC-TYPE"] == "S" and acct["AC-BALANCE"] > 0:
        accrued = accrue(acct, "AC-ACC-CR", acct["AC-BALANCE"] * acct["AC-CR-RATE"])
    if acct["AC-TYPE"] == "C" and acct["AC-BALANCE"] < 0:
        accrued = accrue(acct, "AC-ACC-DR", 0 - acct["AC-BALANCE"] * acct["AC-OD-RATE"])
    if month_end == "Y":
        lk_int, lk_odi = rounded(acct["AC-ACC-CR"], 2), rounded(acct["AC-ACC-DR"], 2)
        remainder = acct["AC-ACC-CR"] - lk_int + acct["AC-ACC-DR"] - lk_odi
        acct["AC-BALANCE"] = acct["AC-BALANCE"] + lk_int - lk_odi
        acct["AC-ACC-CR"], acct["AC-ACC-DR"] = 0, 0
    return lk_int, lk_odi, remainder, accrued


def accrue(acct, field: str, product: Decimal) -> str:
    """WS-PRODUCT S9(11)V9(7); DIVIDE WS-PRODUCT BY 365 GIVING WS-ACCRUAL ROUNDED (6 places); ADD to the accrual."""
    with localcontext() as ctx:
        ctx.prec = 50
        accrual = rounded(truncated(product, 7) / 365, 6)
    acct[field] = acct[field] + accrual
    return "Y"
