"""BKVAL: validate the numbered, duplicate-marked transactions; refuse a bad date or an unsafe day (RC 16)."""
from decimal import Decimal

import records
from cobol import edit
from programs import bkdate, bkorule, bkvrule


def line(*parts: str) -> bytes:
    return "".join(parts).ljust(80).encode("ascii")


def count_line(label: str, n) -> bytes:
    return line(label.ljust(20), edit(Decimal(n), "Z,ZZZ,ZZ9"))


def amount_line(label: str, v) -> bytes:
    return line(label.ljust(20), edit(v, "-Z,ZZZ,ZZZ,ZZZ,ZZ9.99"))


def main(io) -> int:
    bus_date = io.bus_date()
    sc = records.new("SYSCTL", io.first("SYSCTL"))
    valid_date, _ = bkdate.call(bus_date)
    io.output("REPORT")
    if valid_date != "Y":
        return refuse(io, "INVALID BUSINESS DATE", bus_date, sc)
    ok, reason = bkorule.call("VALIDATE", bus_date, sc["SC-LAST-DATE"], sc["SC-OPEN-DATE"], sc["SC-STAGE"])
    if ok != "Y":
        return refuse(io, reason, bus_date, sc)
    for dd in ("VALID", "VALREJ", "CTL"):
        io.output(dd)
    wt, tr = records.new("WORKTRN"), records.new("TRANREC")
    read = valid = rejected = 0
    amount = Decimal(0)
    for rec in io.input("WORKIN"):
        read += 1
        wt.buf[:] = rec
        tr.buf[:] = rec[:80]
        wt["WT-REASON"] = bkvrule.call(tr, bus_date)
        if wt["WT-REASON"] == "   " and wt["WT-DUP"] == "D":
            wt["WT-REASON"] = "V08"
        if wt["WT-REASON"] == "   ":
            valid += 1
            amount += tr["TR-AMOUNT"]
            io.write("VALID", wt.bytes())
        else:
            rejected += 1
            io.write("VALREJ", wt.bytes())
    write_control(io, bus_date, read, valid, rejected, amount)
    write_summary(io, bus_date, read, valid, rejected, amount)
    return 0


def refuse(io, reason: str, bus_date: str, sc) -> int:
    io.write("REPORT", line("BKVAL REFUSED: ", reason.ljust(44)))
    io.write("REPORT", line("DATE ", bus_date, " LAST COMPLETED ", sc["SC-LAST-DATE"], " IN PROGRESS ",
                            sc["SC-OPEN-DATE"]))
    return 16


def write_control(io, bus_date, read, valid, rejected, amount) -> None:
    ct = records.new("CTLREC")
    ct["CT-JOB"], ct["CT-DATE"] = "BKVAL", bus_date
    ct["CT-COUNT-1"], ct["CT-COUNT-2"], ct["CT-COUNT-3"], ct["CT-COUNT-4"] = read, valid, rejected, 0
    ct["CT-AMOUNT-1"], ct["CT-AMOUNT-2"] = amount, 0
    io.write("CTL", ct.bytes())


def write_summary(io, bus_date, read, valid, rejected, amount) -> None:
    io.write("REPORT", line("BKVAL VALIDATION  BUSINESS DATE ", bus_date))
    io.write("REPORT", count_line("RECORDS READ", read))
    io.write("REPORT", count_line("VALID", valid))
    io.write("REPORT", count_line("REJECTED", rejected))
    io.write("REPORT", amount_line("VALID AMOUNT", amount))
