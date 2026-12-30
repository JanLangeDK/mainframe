"""BKORULE: operations guards on SYSCTL (BR-O02, BR-O03, BR-O05). Returns (LK-OK, LK-REASON)."""
from system import ebcdic

NEEDED = {"POST": "OPENED", "POSTED": "POSTING", "INTEREST": "POSTED", "INTDONE": "INTEREST", "REOPEN": "RESTORE"}


def call(function: str, date: str, last: str, open_: str, stage: str) -> tuple[str, str]:
    if last.strip() == "":
        return "N", "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND"
    if function in ("VALIDATE", "OPEN"):
        return check_start(date, last, open_)
    if function in ("RESTART", "COMMIT"):
        return check_in_progress(date, open_)
    return check_stage(function, date, open_, stage)


def check_start(date: str, last: str, open_: str) -> tuple[str, str]:
    if open_.strip() != "":
        return "N", "A DAY IS IN PROGRESS: RESTART OR COMMIT IT"
    if not ebcdic(date.encode()) > ebcdic(last.encode()):
        return "N", "NOT AFTER LAST COMPLETED DATE"
    return "Y", ""


def check_in_progress(date: str, open_: str) -> tuple[str, str]:
    return ("N", "DATE IS NOT THE DAY IN PROGRESS") if open_ != date else ("Y", "")


def check_stage(function: str, date: str, open_: str, stage: str) -> tuple[str, str]:
    if function not in NEEDED:
        return "N", "UNKNOWN FUNCTION"
    ok, reason = check_in_progress(date, open_)
    if ok == "Y" and stage.strip() != NEEDED[function]:
        return "N", "OUT OF ORDER OR ALREADY RUN: SEE BR-O05"
    return ok, reason
