"""BKORULE: operations guards on SYSCTL (BR-O02..O07). Returns (LK-OK, LK-REASON); LK-OK S: go on, record nothing."""
from programs import bkdate
from system import ebcdic

NEEDED = {"POST": "OPENED", "POSTED": "POSTING", "INTEREST": "POSTED", "INTDONE": "INTEREST", "REOPEN": "RESTORE"}


def call(function: str, date: str, sc) -> tuple[str, str]:
    if sc["SC-LAST-DATE"].strip() == "":
        return "N", "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND"
    if function in ("VALIDATE", "OPEN", "BACKUP"):
        return check_start(date, sc)
    if function == "RESTART":
        return check_in_progress(date, sc)
    if function == "RELOAD":
        return "Y", ""
    if function == "COMMIT":
        return check_commit(date, sc)
    if function in ("STATEMNT", "STMTDONE"):
        return check_statements(function, date, sc)
    if function in ("RECON", "RECONOK", "EXCEPTOK"):
        return check_report(date, sc)
    return check_stage(function, date, sc)


def check_start(date: str, sc) -> tuple[str, str]:
    if sc["SC-OPEN-DATE"].strip() != "":
        return "N", "A DAY IS IN PROGRESS: RESTART OR COMMIT IT"
    if not ebcdic(date.encode()) > ebcdic(sc["SC-LAST-DATE"].encode()):
        return "N", "NOT AFTER LAST COMPLETED DATE"
    if sc["SC-LAST-DATE"] != "00000000":
        return check_month(date, sc)
    return "Y", ""


def check_month(date: str, sc) -> tuple[str, str]:
    """The month of the last date, or the next one after its end."""
    yyyy, mm = int(sc["SC-LAST-DATE"][0:4]), int(sc["SC-LAST-DATE"][4:6])
    _, month_end = bkdate.call(sc["SC-LAST-DATE"])
    if month_end == "Y":
        mm += 1
    if mm > 12:
        yyyy, mm = yyyy + 1, 1
    if date[0:6] != f"{yyyy:04d}{mm:02d}":
        return "N", "A MONTH END WOULD BE SKIPPED: SEE BR-O07"
    return "Y", ""


def check_in_progress(date: str, sc) -> tuple[str, str]:
    if sc["SC-OPEN-DATE"].strip() == "" or sc["SC-OPEN-DATE"] != date:
        return "N", "DATE IS NOT THE DAY IN PROGRESS"
    return "Y", ""


def check_commit(date: str, sc) -> tuple[str, str]:
    ok, reason = check_in_progress(date, sc)
    _, month_end = bkdate.call(date)
    if ok == "Y" and (sc["SC-STAGE"].strip() != "INTDONE" or sc["SC-RECON"] != "Y" or sc["SC-EXCEPT"] != "Y"
                      or (month_end == "Y" and sc["SC-STMT"] != "Y")):
        return "N", "DAY IS NOT COMPLETE: SEE BR-O06"
    return ok, reason


def check_statements(function: str, date: str, sc) -> tuple[str, str]:
    needed = "S" if function == "STMTDONE" else " "
    ok, reason = check_in_progress(date, sc)
    _, month_end = bkdate.call(date)
    if ok == "Y" and (sc["SC-STAGE"].strip() != "INTDONE" or sc["SC-STMT"] != needed or month_end != "Y"):
        return "N", "NOT MONTH END, EARLY OR ALREADY RUN: BR-O06"
    return ok, reason


def check_report(date: str, sc) -> tuple[str, str]:
    ok, reason = check_in_progress(date, sc)
    if ok == "Y" and sc["SC-STAGE"].strip() != "INTDONE":
        reason = "INTEREST NOT DONE"
    return ("S", reason) if reason else ("Y", "")


def check_stage(function: str, date: str, sc) -> tuple[str, str]:
    if function not in NEEDED:
        return "N", "UNKNOWN FUNCTION"
    ok, reason = check_in_progress(date, sc)
    if ok == "Y" and sc["SC-STAGE"].strip() != NEEDED[function]:
        return "N", "OUT OF ORDER OR ALREADY RUN: SEE BR-O05"
    return ok, reason
