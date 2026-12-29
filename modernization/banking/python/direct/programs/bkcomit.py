"""BKCOMIT: copy WORK.HIST to the new history generation and record the date as the last completed day."""
import records


def main(io) -> int:
    date = io.bus_date()
    copied = 0
    io.output("HIST")
    for rec in io.input("WORKHIST"):
        io.write("HIST", rec)
        copied += 1
    sc = records.new("SYSCTL")
    sc["SC-LAST-DATE"] = date
    io.write("SYSCTL", sc.bytes())
    io.display(f"BKCOMIT {date} COMMITTED, HISTORY RECORDS {copied:07d}")
    return 0
