"""BKREC: reconcile balances, history and control totals of the day (BR-R01..R06); RC 8 when a check fails."""
from decimal import Decimal

import records
from cobol import edit
from programs import bkrrule
from programs.bkval import amount_line, line
from programs.bkint import remainder_line


class Unset:
    """A numeric field holding spaces (control record missing): using it in a comparison is a data exception."""

    def _fail(self, other):
        raise records.Abend("S0C7")

    __eq__ = __ne__ = __lt__ = __gt__ = _fail
    __hash__ = None


def ctl_value(rec, name):
    """MOVE of a numeric control field; spaces stay spaces (compared later)."""
    return Unset() if rec.raw(name).strip() == "" else rec[name]


def main(io) -> int:
    rt = {"DATE": io.bus_date()}
    acct, hist = records.new("ACCTREC"), records.new("HISTREC")
    rt["BAL-BEFORE"] = sum_balances(io, "ACCTBK", acct)
    rt["BAL-AFTER"] = sum_balances(io, "ACCTMAST", acct)
    sum_history(io, hist, rt)
    read_controls(io, rt)
    bkrrule.call(rt)
    w = io.write
    io.output("REPORT")
    w("REPORT", line("BKREC RECONCILE   BUSINESS DATE ", rt["DATE"]))
    w("REPORT", amount_line("BALANCES BEFORE", rt["BAL-BEFORE"]))
    w("REPORT", amount_line("CREDITS", rt["HP-CREDITS"] + rt["HI-CREDITS"]))
    w("REPORT", amount_line("DEBITS", rt["HP-DEBITS"] + rt["HI-DEBITS"]))
    w("REPORT", amount_line("BALANCES AFTER", rt["BAL-AFTER"]))
    for label, key in (("BR-R01 BALANCES", "R01"), ("BR-R02 RECORD COUNTS", "R02"),
                       ("BR-R03 CONTROL TOTALS", "R03")):
        w("REPORT", line(label.ljust(30), "PASS" if rt[key] == "P" else "FAIL"))
    w("REPORT", remainder_line("BR-R04 DISCARDED", rt["INT-REMAINDER"]))
    dt = read_detail(io)
    if dt["DT-R05"] != "P":
        write_accounts(io, dt)
    if dt["DT-R06"] != "P":
        write_movements(io, dt)
    passed = all(x == "P" for x in (rt["R01"], rt["R02"], rt["R03"], dt["DT-R05"], dt["DT-R06"]))
    return 0 if passed else 8


def read_detail(io):
    """No result from BKRACC is a failure."""
    found = io.input("DETCTL")
    if found:
        return records.new("DETCTL", found[0])
    dt = records.new("DETCTL")
    for name in ("DT-ACCTS", "DT-EXPECTED", "DT-FOUND", "DT-MOVES", "DT-MOVE-SEQ"):
        dt[name] = 0
    dt["DT-R05"] = dt["DT-R06"] = "F"
    return dt


def number_line(label: str, n) -> bytes:
    return line(label.ljust(30), edit(n, "ZZ,ZZ9"))


def write_accounts(io, dt) -> None:
    w = io.write
    w("REPORT", line("BR-R05 ACCOUNTS".ljust(30), "FAIL"))
    w("REPORT", number_line("  ACCOUNTS IN ERROR", dt["DT-ACCTS"]))
    note = "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" if dt["DT-EXPECTED"] == dt["DT-FOUND"] else ""
    w("REPORT", line("  FIRST: ACCOUNT ", dt["DT-ACCT"], note))
    w("REPORT", amount_line("  EXPECTED BALANCE", dt["DT-EXPECTED"]))
    w("REPORT", amount_line("  BALANCE FOUND", dt["DT-FOUND"]))


def write_movements(io, dt) -> None:
    w = io.write
    w("REPORT", line("BR-R06 TRANSACTIONS".ljust(30), "FAIL"))
    w("REPORT", number_line("  MOVEMENTS IN ERROR", dt["DT-MOVES"]))
    w("REPORT", line("  FIRST: ", dt["DT-KIND"], " ACCOUNT ", dt["DT-MOVE-ACCT"], " SEQ ", dt.raw("DT-MOVE-SEQ"), " ID ",
                     dt["DT-MOVE-ID"]))


def sum_balances(io, dd, acct) -> Decimal:
    total = Decimal(0)
    for rec in io.input(dd):
        acct.buf[:] = rec
        total += acct["AC-BALANCE"]
    return total


def sum_history(io, hist, rt) -> None:
    for k in ("HP", "HI"):
        rt[f"{k}-COUNT"], rt[f"{k}-CREDITS"], rt[f"{k}-DEBITS"] = 0, Decimal(0), Decimal(0)
    for rec in io.input("HIST"):
        hist.buf[:] = rec
        k = "HI" if hist["HI-SEQ"] == 999999 else "HP"
        rt[f"{k}-COUNT"] += 1
        if hist["HI-AMOUNT"] > 0:
            rt[f"{k}-CREDITS"] += hist["HI-AMOUNT"]
        else:
            rt[f"{k}-DEBITS"] -= hist["HI-AMOUNT"]


def control(io, dd):
    return records.new("CTLREC", io.first(dd))


def read_controls(io, rt) -> None:
    ct = control(io, "VALCTL")
    rt["VAL-DATE"] = ct["CT-DATE"]
    rt["VAL-READ"], rt["VAL-VALID"], rt["VAL-REJECTED"] = (ctl_value(ct, f"CT-COUNT-{i}") for i in (1, 2, 3))
    ct = control(io, "POSTCTL")
    rt["POST-DATE"] = ct["CT-DATE"]
    rt["POST-POSTED"], rt["POST-REJECTED"], rt["POST-HISTORY"] = (ctl_value(ct, f"CT-COUNT-{i}") for i in (1, 2, 3))
    rt["POST-CREDITS"], rt["POST-DEBITS"] = ctl_value(ct, "CT-AMOUNT-1"), ctl_value(ct, "CT-AMOUNT-2")
    ct = control(io, "INTCTL")
    rt["INT-DATE"] = ct["CT-DATE"]
    rt["INT-HISTORY"] = ctl_value(ct, "CT-COUNT-3")
    rt["INT-CREDITS"], rt["INT-DEBITS"] = ctl_value(ct, "CT-AMOUNT-1"), ctl_value(ct, "CT-AMOUNT-2")
    rt["INT-REMAINDER"] = ctl_value(ct, "CT-REMAINDER")
