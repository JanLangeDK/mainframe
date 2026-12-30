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


def accounts_failed(count, acct, expected, found):
    """BR-R05 lines: accounts in error and the first one (lowest number)."""
    note = "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" if expected == found else ""
    return "\n".join(["BR-R05 ACCOUNTS".ljust(30) + "FAIL", "  ACCOUNTS IN ERROR".ljust(30) + f"{count:>6}",
                      f"  FIRST: ACCOUNT {acct:0>10}{note}", "  EXPECTED BALANCE".ljust(20) + signed(expected, 2, 20),
                      "  BALANCE FOUND".ljust(20) + signed(found, 2, 20)]) + "\n"


def movements_failed(count, kind, acct, tran_id, seq=1):
    """BR-R06 lines: movements in error and the first one (lowest account, then sequence)."""
    return "\n".join(["BR-R06 TRANSACTIONS".ljust(30) + "FAIL", "  MOVEMENTS IN ERROR".ljust(30) + f"{count:>6}",
                      f"  FIRST: {kind:<8} ACCOUNT {acct:0>10} SEQ {seq:06d} ID {tran_id}"]) + "\n"
