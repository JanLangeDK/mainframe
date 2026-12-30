"""BKCTL: run an operations guard (BKORULE) from a control card; all but VALIDATE and COMMIT record the day in
progress and its stage in SYSCTL (BR-O05)."""
import records
from programs import bkorule


def main(io) -> int:
    card = io.first("CTLCARD").decode("ascii")
    function, date = card[0:8], card[8:16]
    sc = records.new("SYSCTL", io.first("SYSCTL"))
    ok, reason = bkorule.call(function.strip(), date, sc["SC-LAST-DATE"], sc["SC-OPEN-DATE"],
                              sc["SC-STAGE"])
    if ok != "Y":
        io.display(f"BKCTL {function} {date} REFUSED: {reason.ljust(44)}")
        io.display(f"BKCTL LAST COMPLETED {sc['SC-LAST-DATE']} IN PROGRESS {sc['SC-OPEN-DATE']} {sc['SC-STAGE']}")
        return 16
    if function.strip() not in ("VALIDATE", "COMMIT"):
        record_stage(io, sc, function.strip(), date)
    io.display(f"BKCTL {function} {date} OK")
    return 0


def record_stage(io, sc, function: str, date: str) -> None:
    sc["SC-OPEN-DATE"] = date
    sc["SC-STAGE"] = function
    if function in ("OPEN", "REOPEN"):
        sc["SC-STAGE"] = "OPENED"
    if function == "POST":
        sc["SC-STAGE"] = "POSTING"
    if function == "RESTART":
        sc["SC-STAGE"] = "RESTORE"
    io.write("SYSCTL", sc.bytes())
