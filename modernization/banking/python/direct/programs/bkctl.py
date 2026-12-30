"""BKCTL: run an operations guard (BKORULE) from a control card; all but BACKUP and COMMIT record the day in
progress, its stage (BR-O05) and the passed checks (BR-O06) in SYSCTL. BACKUP also needs the validation control record
of this date (VALCTL)."""
import records
from programs import bkorule

MARKS = {"RECON": ("SC-RECON", " "), "RELOAD": ("SC-RECON", " "), "RECONOK": ("SC-RECON", "Y"),
         "STATEMNT": ("SC-STMT", "S"), "STMTDONE": ("SC-STMT", "Y"), "EXCEPTOK": ("SC-EXCEPT", "Y")}


def main(io) -> int:
    card = io.first("CTLCARD").decode("ascii")
    function, date = card[0:8], card[8:16]
    sc = records.new("SYSCTL", io.first("SYSCTL"))
    ok, reason = bkorule.call(function.strip(), date, sc)
    if function.strip() == "BACKUP" and ok == "Y":
        ok, reason = check_validation(io, date)
    if ok == "S":
        io.display(f"BKCTL {function} {date} NOT RECORDED: {reason.ljust(44)}")
        return 0
    if ok != "Y":
        io.display(f"BKCTL {function} {date} REFUSED: {reason.ljust(44)}")
        io.display(f"BKCTL LAST COMPLETED {sc['SC-LAST-DATE']} IN PROGRESS {sc['SC-OPEN-DATE']} {sc['SC-STAGE']}")
        return 16
    if function.strip() not in ("VALIDATE", "BACKUP", "COMMIT"):
        record_result(io, sc, function.strip(), date)
    io.display(f"BKCTL {function} {date} OK")
    return 0


def check_validation(io, date: str) -> tuple[str, str]:
    if records.new("CTLREC", io.first("VALCTL"))["CT-DATE"] != date:
        return "N", "LAST GOOD VALIDATION IS NOT OF THIS DATE"
    return "Y", ""


def record_result(io, sc, function: str, date: str) -> None:
    if function in MARKS:
        name, value = MARKS[function]
        sc[name] = value
    else:
        set_stage(sc, function, date)
    io.write("SYSCTL", sc.bytes())


def set_stage(sc, function: str, date: str) -> None:
    for name in ("SC-RECON", "SC-STMT", "SC-EXCEPT"):
        sc[name] = " "
    sc["SC-OPEN-DATE"] = date
    sc["SC-STAGE"] = function
    if function in ("OPEN", "REOPEN"):
        sc["SC-STAGE"] = "OPENED"
    if function == "POST":
        sc["SC-STAGE"] = "POSTING"
    if function == "RESTART":
        sc["SC-STAGE"] = "RESTORE"
