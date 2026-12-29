"""Month-end statements (BR-S01, BR-S02) over two business days on the base masters.

20270130: S1 DEP 1001 100.00 -> 1600.00; S2 WDL 2001 200.00 -> -150.00, crosses 0: FEE 25.00 -> -175.00;
          S3 XFR 1002->1001 1000.00 -> 1002 24000.00, 1001 2600.00.
          Interest (not month end): 1002 R1(24000, .025) = 600/365 = 1.6438356.. -> 1.643836;
          2001 R1(175, .18) = 31.5/365 = 0.0863013.. -> 0.086301.
20270131: S4 DEP 2001 300.00 -> 125.00; S5 WDL 1001 2700.00 (available 3100.00) -> -100.00, crosses 0: FEE -> -125.00.
          Interest, month end: 1002 accrues 1.643836 -> 3.287672, INT 3.29 -> 24003.29 (discarded -0.002328);
          2001 balance 125.00 > 0 no accrual, ODI R2(0.086301) = 0.09 -> 124.91 (discarded -0.003699);
          1001 R1(125, .18) = 22.5/365 = 0.0616438.. -> 0.061644, ODI 0.06 -> -125.06 (discarded +0.001644).
Statements: all four accounts (movements or non-zero balance); opening = load balance; closing = master.
Afterwards each statement opening balance = closing balance.
"""
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).parent


def card(n, day, typ, acct, to, cents, text):
    c = f"S{n:011d}{day}{typ}{acct:0>10}{(to and f'{to:0>10}'):<10}{cents:011d}BR{text:<24}"
    assert len(c) == 80
    return c.rstrip()


def amt(v, int_digits):
    """Edit picture -Z..Z9.99 with a fixed leading sign and comma groups (width = sign + digits + commas + .99)."""
    v = D(v)
    width = int_digits + (int_digits - 1) // 3 + 3
    return ("-" if v < 0 else " ") + f"{abs(v):,.2f}".rjust(width)


# (date, seq, type, tran id, text, amount, running) per account, in posting order - hand-derived above
MOVES = {
    "1001": ("1500.00", [("20270130", 1, "DEP", "S00000000001", "DEPOSIT", "100.00", "1600.00"),
                         ("20270130", 3, "XFI", "S00000000003", "SAVINGS TO CURRENT", "1000.00", "2600.00"),
                         ("20270131", 2, "WDL", "S00000000005", "INTO OVERDRAFT", "-2700.00", "-100.00"),
                         ("20270131", 2, "FEE", "S00000000005", "INTO OVERDRAFT", "-25.00", "-125.00"),
                         ("20270131", 999999, "ODI", "INTEREST", "OVERDRAFT INTEREST", "-0.06", "-125.06")]),
    "1002": ("25000.00", [("20270130", 3, "XFO", "S00000000003", "SAVINGS TO CURRENT", "-1000.00", "24000.00"),
                          ("20270131", 999999, "INT", "INTEREST", "CREDIT INTEREST", "3.29", "24003.29")]),
    "2001": ("50.00", [("20270130", 2, "WDL", "S00000000002", "CASH", "-200.00", "-150.00"),
                       ("20270130", 2, "FEE", "S00000000002", "CASH", "-25.00", "-175.00"),
                       ("20270131", 1, "DEP", "S00000000004", "SALARY", "300.00", "125.00"),
                       ("20270131", 999999, "ODI", "INTEREST", "OVERDRAFT INTEREST", "-0.09", "124.91")]),
    "3001": ("1000.00", []),
}
CUSTOMER = {"1001": "00000001", "1002": "00000001", "2001": "00000002", "3001": "00000003"}
NAMES = {"00000001": ["ANNA EXAMPLE", "12 TEST STREET", "00100 SAMPLETOWN", ""],
         "00000002": ["BEN SYNTHETIC", "01 DEMO ROAD", "", ""], "00000003": ["CARA FICTIONAL", "07 MOCK LANE", "", ""]}


def statement_report():
    lines = ["BKSTM STATEMENTS  PERIOD 202701"]
    for acct, (opening, moves) in MOVES.items():
        cust = CUSTOMER[acct]
        lines.append(f"STATEMENT ACCOUNT {acct:0>10} CUSTOMER {cust}")
        lines += [("    " + t).rstrip() for t in NAMES[cust]]
        lines.append("OPENING BALANCE".ljust(74) + amt(opening, 10))
        closing = opening
        for day, seq, typ, tid, text, amount, running in moves:
            lines.append(f"{day} {seq:06d} {typ} {tid:<12} {text:<24} {amt(amount, 9)} {amt(running, 10)}")
            closing = running
        lines += ["CLOSING BALANCE".ljust(74) + amt(closing, 10), ""]
    return "\n".join(lines + ["STATEMENTS".ljust(20) + "4".rjust(9), "BR-S02 CLOSING = MASTER".ljust(30) + "PASS"]) + "\n"


def acr(no, opening):
    """ACR line: accruals reset by month-end interest; opening = closing balance after BKSTM (BR-S01)."""
    return f"{no:0>10} ACR +000000000.000000 +000000000.000000 {opening}"


def dump():
    return "\n".join([
        "0000001001 00000001 CA -00000000125.06 0000500.00 .00000 .18000 20270131 20270131",
        acr("1001", "-00000000125.06"),
        "0000001002 00000001 SA +00000024003.29 0000000.00 .02500 .00000 20270131",
        acr("1002", "+00000024003.29"),
        "0000002001 00000002 CA +00000000124.91 0001000.00 .00000 .18000 20270131 20270130",
        acr("2001", "+00000000124.91"),
        "0000003001 00000003 CF +00000001000.00 0000000.00 .00000 .18000 20261201",
        acr("3001", "+00000001000.00"),
        *(HERE.parent / "posting" / "expected_dump.txt").read_text().splitlines()[8:]]) + "\n"


if __name__ == "__main__":
    (HERE / "transactions_20270130.txt").write_text("\n".join([
        card(1, "20270130", "DEP", "1001", "", 10000, "DEPOSIT"),
        card(2, "20270130", "WDL", "2001", "", 20000, "CASH"),
        card(3, "20270130", "XFR", "1002", "1001", 100000, "SAVINGS TO CURRENT")]) + "\n")
    (HERE / "transactions_20270131.txt").write_text("\n".join([
        card(4, "20270131", "DEP", "2001", "", 30000, "SALARY"),
        card(5, "20270131", "WDL", "1001", "", 270000, "INTO OVERDRAFT")]) + "\n")
    (HERE / "expected_bkstm.txt").write_text(statement_report())
    (HERE / "expected_dump.txt").write_text(dump())
