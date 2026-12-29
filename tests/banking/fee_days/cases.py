"""Overdraft fee on two dates (BR-P05) and a debit interest tie (R2), on the base masters. All values by hand.

20270130: F1 WDL 2001 100.00: 50.00 -> -50.00, crosses 0: FEE -> -75.00; F2 DEP 2001 175.00 -> 100.00.
          Posted 2, history 3, fees 1, credits 175.00, debits 100.00 + 25.00 = 125.00.
          Interest: 1002 R1(25000, .025) = 625/365 = 1.7123287.. -> 1.712329; 2001 is positive, no accrual.
20270131: F3 WDL 2001 166.25: 100.00 -> -66.25, crosses 0 on a new date: FEE again -> -91.25.
          Posted 1, history 2, fees 1, credits 0.00, debits 191.25.
          Interest, month end: 1002 accrues to 3.424658, INT 3.42 -> 25003.42 (discarded +0.004658);
          2001 R1(91.25, .18) = 16.425/365 = 0.045000 exactly, ODI half up 0.05 -> -91.30 (discarded -0.005000).
          Half-even would give 0.04. Accrued 2, history 2, discarded -0.000342. 1001 and 3001 do not move.
"""
from pathlib import Path

HERE = Path(__file__).parent


def card(n, day, typ, cents, text):
    c = f"F{n:011d}{day}{typ}{2001:010d}{'':10}{cents:011d}BR{text:<24}"
    assert len(c) == 80
    return c.rstrip()


def count(label, n):
    return label.ljust(20) + str(n).rjust(9)


def money(label, text):
    return label.ljust(20) + text.rjust(21)


def posting(day, posted, history, credits, debits):
    return [f"BKPOST POSTING    BUSINESS DATE {day}", count("POSTED", posted), count("REJECTED", 0),
            count("HISTORY RECORDS", history), count("OVERDRAFT FEES", 1), money("CREDITS", credits),
            money("DEBITS", debits)]


INTEREST = ["BKINT INTEREST    BUSINESS DATE 20270131  MONTH END Y", count("ACCOUNTS READ", 4), count("ACCRUED", 2),
            count("HISTORY RECORDS", 2), money("CREDIT INTEREST", "3.42"), money("DEBIT INTEREST", "0.05"),
            "DISCARDED SUB-CENT".ljust(20) + "-" + "0.000342".rjust(16)]
ZERO = "ACR +000000000.000000 +000000000.000000"
# after the month end every statement opening balance is the closing balance (BR-S01)
ACCOUNTS = ["0000001001 00000001 CA +00000001500.00 0000500.00 .00000 .18000 20261201",
            f"0000001001 {ZERO} +00000001500.00",
            "0000001002 00000001 SA +00000025003.42 0000000.00 .02500 .00000 20270131",
            f"0000001002 {ZERO} +00000025003.42",
            "0000002001 00000002 CA -00000000091.30 0001000.00 .00000 .18000 20270131 20270131",
            f"0000002001 {ZERO} -00000000091.30",
            "0000003001 00000003 CF +00000001000.00 0000000.00 .00000 .18000 20261201",
            f"0000003001 {ZERO} +00000001000.00"]


def write(name, lines):
    (HERE / name).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    write("transactions_20270130.txt", [card(1, "20270130", "WDL", 10000, "INTO OVERDRAFT"),
                                        card(2, "20270130", "DEP", 17500, "BACK IN CREDIT")])
    write("transactions_20270131.txt", [card(3, "20270131", "WDL", 16625, "INTO OVERDRAFT AGAIN")])
    write("expected_bkpost_20270130.txt", posting("20270130", 2, 3, "175.00", "125.00"))
    write("expected_bkpost_20270131.txt", posting("20270131", 1, 2, "0.00", "191.25"))
    write("expected_bkint_20270131.txt", INTEREST)
    customers = (HERE.parent / "posting" / "expected_dump.txt").read_text().splitlines()[8:]
    write("expected_dump.txt", ACCOUNTS + customers)
