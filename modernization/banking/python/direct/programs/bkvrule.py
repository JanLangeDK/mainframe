"""BKVRULE: first failing validation rule BR-V01..V07 of one transaction (reason code or spaces)."""
from decimal import Decimal

from cobol import numeric

ZERO_ACCT = "0000000000"


def call(tr, bus_date: str) -> str:
    if tr["TR-ID"] == " " * 12:
        return "V01"
    if not numeric(tr["TR-DATE"]) or tr["TR-DATE"] != bus_date:
        return "V02"
    if tr["TR-TYPE"] not in ("DEP", "WDL", "XFR"):
        return "V03"
    if not numeric(tr["TR-ACCT"]) or tr["TR-ACCT"] == ZERO_ACCT:
        return "V04"
    if tr["TR-TYPE"] == "XFR" and (not numeric(tr["TR-TO-ACCT"]) or tr["TR-TO-ACCT"] == ZERO_ACCT
                                   or tr["TR-TO-ACCT"] == tr["TR-ACCT"]):
        return "V05"
    if tr["TR-TYPE"] != "XFR" and tr["TR-TO-ACCT"] != " " * 10:
        return "V05"
    if not numeric(tr["TR-AMOUNT-X"]):
        return "V06"
    if tr["TR-AMOUNT"] == 0 or tr["TR-AMOUNT"] > Decimal("50000.00"):
        return "V06"
    if tr["TR-CHANNEL"] not in ("BR", "AT", "ON"):
        return "V07"
    if tr["TR-CHANNEL"] == "AT" and tr["TR-TYPE"] == "WDL" and tr["TR-AMOUNT"] > Decimal("1000.00"):
        return "V07"
    return "   "
