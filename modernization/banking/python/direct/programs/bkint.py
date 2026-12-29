"""BKINT: interest for every account (BKIRULE); INT / ODI history appended to WORK.HIST; control totals."""
from decimal import Decimal

import records
from cobol import edit
from programs import bkdate, bkirule
from programs.bkval import amount_line, count_line, line
from system import Ksds


def remainder_line(label: str, v) -> bytes:
    return line(label.ljust(20), edit(v, "-Z,ZZZ,ZZ9.999999"))


def main(io) -> int:
    bus_date = io.bus_date()
    valid_date, month_end = bkdate.call(bus_date)
    io.output("REPORT")
    if valid_date != "Y":
        io.write("REPORT", line("BKINT REFUSED: INVALID BUSINESS DATE"))
        return 16
    io.output("HIST")
    io.output("CTL")
    mast = Ksds(io, "ACCTMAST", 1, 10, update=True)
    acct, hist = records.new("ACCTREC"), records.new("HISTREC")
    read = accruals = history = 0
    int_total = odi_total = rem_total = Decimal(0)
    while (data := mast.read_next()) is not None:
        acct.buf[:] = data
        read += 1
        lk_int, lk_odi, remainder, accrued = bkirule.call(acct, month_end)
        accruals += accrued == "Y"
        rem_total += remainder
        if lk_int != 0:
            int_total += lk_int
            write_history(io, hist, acct, bus_date, "INT", "1", lk_int, acct["AC-BALANCE"] + lk_odi,
                          "CREDIT INTEREST")
            history += 1
        if lk_odi != 0:
            odi_total += lk_odi
            write_history(io, hist, acct, bus_date, "ODI", "2", 0 - lk_odi, acct["AC-BALANCE"], "OVERDRAFT INTEREST")
            history += 1
        if acct["AC-STATUS"] == "A":
            mast.rewrite(acct.bytes())
    ct = records.new("CTLREC")
    ct["CT-JOB"], ct["CT-DATE"] = "BKINT", bus_date
    ct["CT-COUNT-1"], ct["CT-COUNT-2"], ct["CT-COUNT-3"], ct["CT-COUNT-4"] = read, accruals, history, 0
    ct["CT-AMOUNT-1"], ct["CT-AMOUNT-2"], ct["CT-REMAINDER"] = int_total, odi_total, rem_total
    io.write("CTL", ct.bytes())
    w = io.write
    w("REPORT", line("BKINT INTEREST    BUSINESS DATE ", bus_date, "  MONTH END ", month_end))
    for label, n in (("ACCOUNTS READ", read), ("ACCRUED", accruals), ("HISTORY RECORDS", history)):
        w("REPORT", count_line(label, n))
    w("REPORT", amount_line("CREDIT INTEREST", int_total))
    w("REPORT", amount_line("DEBIT INTEREST", odi_total))
    w("REPORT", remainder_line("DISCARDED SUB-CENT", rem_total))
    return 0


def write_history(io, hist, acct, bus_date, kind, leg, amount, balance, text) -> None:
    hist["HI-TYPE"], hist["HI-LEG"], hist["HI-AMOUNT"], hist["HI-BALANCE"], hist["HI-TEXT"] = (
        kind, leg, amount, balance, text)
    hist["HI-DATE"] = acct["AC-LAST-ACT"] = bus_date
    hist["HI-ACCT"], hist["HI-SEQ"], hist["HI-TRAN-ID"] = acct["AC-NO"], 999999, "INTEREST"
    io.write("HIST", hist.bytes())
