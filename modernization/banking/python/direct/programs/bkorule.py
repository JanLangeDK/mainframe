"""BKORULE: operations guards on SYSCTL (BR-O02, BR-O03). Returns (LK-OK, LK-REASON)."""
from system import ebcdic


def call(function: str, date: str, last: str, open_: str) -> tuple[str, str]:
    if last.strip() == "":
        return "N", "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND"
    if function in ("VALIDATE", "OPEN"):
        return check_start(date, last, open_)
    if function in ("RESTART", "COMMIT"):
        return check_in_progress(date, open_)
    return "N", "UNKNOWN FUNCTION"


def check_start(date: str, last: str, open_: str) -> tuple[str, str]:
    if open_.strip() != "":
        return "N", "A DAY IS IN PROGRESS: RESTART OR COMMIT IT"
    if not ebcdic(date.encode()) > ebcdic(last.encode()):
        return "N", "NOT AFTER LAST COMPLETED DATE"
    return "Y", ""


def check_in_progress(date: str, open_: str) -> tuple[str, str]:
    return ("N", "DATE IS NOT THE DAY IN PROGRESS") if open_ != date else ("Y", "")
