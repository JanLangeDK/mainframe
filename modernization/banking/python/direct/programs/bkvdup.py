"""BKVDUP: input sorted by transaction id and sequence; mark every repeat of an id 'D' (BR-V08)."""
import records


def main(io) -> int:
    wt, tr = records.new("WORKTRN"), records.new("TRANREC")
    io.output("WORKOUT")
    prev_id, first = "", True
    for rec in io.input("WORKIN"):
        wt.buf[:] = rec
        tr.buf[:] = wt.bytes()[:80]
        if not first and tr["TR-ID"] == prev_id:
            wt["WT-DUP"] = "D"
        prev_id, first = tr["TR-ID"], False
        io.write("WORKOUT", wt.bytes())
    return 0
