"""Expected BKREC report text, formatted per the program's edit pictures (shared by banking cases)."""
from decimal import Decimal as D


def signed(v, places, width):
    """Edit picture with a fixed sign in the first column, e.g. -Z,ZZZ,ZZZ,ZZZ,ZZ9.99."""
    v = D(v)
    return ("-" if v < 0 else " ") + f"{abs(v):,.{places}f}".rjust(width)


def report(day, before, credits, debits, after, r01, r02, r03, remainder="0"):
    money = [("BALANCES BEFORE", before), ("CREDITS", credits), ("DEBITS", debits), ("BALANCES AFTER", after)]
    rules = [("BR-R01 BALANCES", r01), ("BR-R02 RECORD COUNTS", r02), ("BR-R03 CONTROL TOTALS", r03)]
    return "\n".join([f"BKREC RECONCILE   BUSINESS DATE {day}",
                      *(label.ljust(20) + signed(v, 2, 20) for label, v in money),
                      *(label.ljust(30) + result for label, result in rules),
                      "BR-R04 DISCARDED".ljust(20) + signed(remainder, 6, 16)]) + "\n"
