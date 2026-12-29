"""Posting test case (BR-P01..P06). Writes transactions.txt; expected results are hand-derived below.

Start: base masters - 1001 C bal 1500.00 OD 500.00 | 1002 S bal 25000.00 | 2001 C bal 50.00 OD 1000.00 |
3001 C frozen bal 1000.00. All transactions pass validation (date 20270101).
"""
from pathlib import Path

D = "20270101"
CASES = [
    # id, type, acct, to, amount (cents), channel, text    -> expected (hand-derived)
    ("P01", "DEP", "1001", "", 20000, "BR", "DEPOSIT"),              # 1001 1500.00 -> 1700.00
    ("P02", "WDL", "1001", "", 230000, "BR", "OVER AVAILABLE"),      # avail 2200.00 < 2300.00: P03
    ("P03", "WDL", "1001", "", 200000, "BR", "INTO OVERDRAFT"),      # -> -300.00, crosses 0: FEE -> -325.00
    ("P04", "WDL", "1001", "", 10000, "BR", "ALREADY OVERDRAWN"),    # avail 175.00; -> -425.00, no fee (was <0)
    ("P05", "XFR", "1002", "2001", 100000, "ON", "SAVINGS TO CURRENT"),  # 1002 24000.00, 2001 1050.00
    ("P06", "XFR", "1002", "9999", 10000, "ON", "TO MISSING"),       # P01 (to-account)
    ("P07", "WDL", "9998", "", 1000, "BR", "MISSING ACCOUNT"),       # P01
    ("P08", "DEP", "3001", "", 1000, "BR", "FROZEN ACCOUNT"),        # P02
    ("P09", "XFR", "2001", "3001", 1000, "ON", "TO FROZEN"),         # P02 (to-account), 2001 untouched
    ("P10", "XFR", "1002", "1001", 2400001, "ON", "SAVINGS OVER"),   # savings avail 24000.00: P03
    ("P11", "XFR", "1002", "1001", 2400000, "ON", "SAVINGS ALL"),    # 1002 0.00, 1001 -425.00 -> 23575.00
    ("P12", "WDL", "2001", "", 110000, "BR", "CURRENT INTO OD"),     # 1050.00 -> -50.00, FEE -> -75.00
    ("P13", "WDL", "2001", "", 1000, "BR", "OVERDRAWN AGAIN"),       # -> -85.00, no fee
    ("P14", "DEP", "2001", "", 10000, "BR", "BACK IN CREDIT"),       # -> 15.00
    ("P15", "WDL", "2001", "", 2000, "BR", "SECOND CROSSING"),       # -> -5.00, crosses 0 but fee already today
    ("P16", "WDL", "2001", "", 99500, "BR", "EXACTLY AVAILABLE"),    # avail 995.00 = amount: -> -1000.00
    ("P17", "WDL", "2001", "", 1, "BR", "ONE CENT OVER"),            # avail 0.00 < 0.01: P03
]


def card(i, typ, acct, to, cents, ch, text):
    c = f"T{i:0>11}{D}{typ}{acct:0>10}{(to and f'{to:0>10}'):<10}{cents:011d}{ch}{text:<24}"
    assert len(c) == 80, c
    return c.rstrip()


if __name__ == "__main__":
    rows = [card(c[0][1:], *c[1:]) for c in CASES]
    Path(__file__).with_name("transactions.txt").write_text("\n".join(rows) + "\n")
