"""BKDATE: validate a business date YYYYMMDD and tell whether it is the last day of its month."""
from cobol import numeric

DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def call(date: str) -> tuple[str, str]:
    """(LK-VALID, LK-MONTH-END)."""
    if not numeric(date) or not 1 <= int(date[4:6]) <= 12 or int(date[6:8]) < 1:
        return "N", "N"
    yyyy, mm, dd = int(date[0:4]), int(date[4:6]), int(date[6:8])
    last = 29 if mm == 2 and leap_year(yyyy) else DAYS[mm - 1]
    if dd > last:
        return "N", "N"
    return "Y", "Y" if dd == last else "N"


def leap_year(yyyy: int) -> bool:
    return yyyy % 4 == 0 and (yyyy % 100 != 0 or yyyy % 400 == 0)
