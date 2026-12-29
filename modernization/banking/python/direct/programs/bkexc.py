"""BKEXC: exceptions report of the day's rejects (sorted by reason, id, sequence) with totals per reason."""
from decimal import Decimal

import records
from cobol import edit
from programs import bketext


def main(io) -> int:
    date = io.bus_date()
    w = io.write
    io.output("REPORT")
    w("REPORT", f"BKEXC EXCEPTIONS  BUSINESS DATE {date}".encode("ascii"))
    wt = records.new("WORKTRN")
    prev, group, total = "   ", 0, 0
    for rec in io.input("REJECTS"):
        wt.buf[:] = rec
        if wt["WT-REASON"] != prev and prev != "   ":
            write_group(io, prev, group)
            group = 0
        prev = wt["WT-REASON"]
        w("REPORT", " ".join([wt["WT-REASON"], bketext.call(wt["WT-REASON"]), wt.raw("WT-SEQ"),
                              wt["WT-TRAN"]]).encode("ascii"))
        group += 1
        total += 1
    if prev != "   ":
        write_group(io, prev, group)
    w("REPORT", ("TOTAL EXCEPTIONS".ljust(35) + edit(Decimal(total), "Z,ZZZ,ZZ9")).encode("ascii"))
    return 0


def write_group(io, reason: str, count: int) -> None:
    io.write("REPORT", (f"TOTAL {reason} {bketext.call(reason)}" + edit(Decimal(count), "Z,ZZZ,ZZ9")).encode("ascii"))
