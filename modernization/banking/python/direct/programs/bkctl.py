"""BKCTL: run an operations guard (BKORULE) from a control card; OPEN records the day in progress in SYSCTL."""
import records
from programs import bkorule


def main(io) -> int:
    card = io.first("CTLCARD").decode("ascii")
    function, date = card[0:8], card[8:16]
    sc = records.new("SYSCTL", io.first("SYSCTL"))
    ok, reason = bkorule.call(function.strip(), date, sc["SC-LAST-DATE"], sc["SC-OPEN-DATE"])
    if ok != "Y":
        io.display(f"BKCTL {function} {date} REFUSED: {reason.ljust(44)}")
        io.display(f"BKCTL LAST COMPLETED {sc['SC-LAST-DATE']} IN PROGRESS {sc['SC-OPEN-DATE']}")
        return 16
    if function.strip() == "OPEN":
        sc["SC-OPEN-DATE"] = date
        io.write("SYSCTL", sc.bytes())
    io.display(f"BKCTL {function} {date} OK")
    return 0
