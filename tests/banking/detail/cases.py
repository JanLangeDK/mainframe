"""Errors that compensate each other (BR-R05, BR-R06), base masters: 1001 1,500.00, 1002 25,000.00, 2001 50.00, 3001 1,000.00 = 27,550.00.

Each day one transaction is posted, then BKFIXV replaces it in WORK.VALID by what was asked for: 100.00 from 1001 to 1002. All
totals agree, so R01-R03 pass. The restart posts what was asked for. No day is a month end: R04 is 0 and no interest is posted.
20270104 posted 200.00: 1001 1,300.00 (asked 1,400.00), 1002 25,200.00 (25,100.00): 2 accounts; both movements differ.
         After the restart 1001 1,400.00, 1002 25,100.00.
20270105 credited to 2001: 1001 1,300.00 is right; 1002 25,100.00 (25,200.00) and 2001 150.00 (50.00): 2 accounts; the credit to
         1002 is missing, that to 2001 is extra. After the restart 1001 1,300.00, 1002 25,200.00.
20270106 posted as a withdrawal: 1001 1,200.00 is right, its movement has the wrong type; 1002 25,200.00 (25,300.00): 1 account,
         its credit is missing. After = 27,450.00. After the restart 1001 1,200.00, 1002 25,300.00.
20270107 no transactions; masters loaded with 1001 1,100.00 and 1002 25,400.00 (sum still 27,550.00): 2 accounts, history right.
20270108 a withdrawal of 9,000.00 rejected (P03: 1,200.00 + limit 500.00): 1001 1,200.00 (1,100.00), 1002 25,300.00 (25,400.00): 2
         accounts; the reject is not what was asked for, both movements of the transfer are missing: 3 errors, the reject first.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from rec_report import accounts_failed, movements_failed, report  # noqa: E402

SUM = "27550.00"
POSTED = {1: ("20270104", "XFR", "1002", 20000), 2: ("20270105", "XFR", "2001", 10000), 3: ("20270106", "WDL", "", 10000),
          5: ("20270108", "WDL", "", 900000)}


def card(n, day, kind, to, cents, text):
    return f"D{n:011d}{day}{kind}{'1001':0>10}{to and to.zfill(10):<10}{cents:011d}BR{text}\n"


def passed(day, credits, debits, after):
    return report(day, SUM, credits, debits, after, "PASS", "PASS", "PASS")


if __name__ == "__main__":
    (HERE / "empty.txt").write_text("")
    for n, (day, kind, to, cents) in POSTED.items():
        (HERE / f"posted_{n}.txt").write_text(card(n, day, kind, to, cents, "NOT WHAT WAS ASKED FOR"))
        (HERE / f"asked_{n}.txt").write_text(card(n, day, "XFR", "1002", 10000, "TRANSFER"))
        (HERE / f"expected_bkrec_{n}_ok.txt").write_text(passed(day, "100.00", "100.00", SUM))
    base = (HERE.parent / "base/accounts.txt").read_text()
    (HERE / "accounts_shifted.txt").write_text(base.replace("0000000150000", "0000000110000").replace("0000002500000", "0000002540000"))
    bad = {
        1: passed("20270104", "200.00", "200.00", SUM) + accounts_failed(2, "1001", "1400.00", "1300.00")
        + movements_failed(2, "DIFFERS", "1001", "D00000000001"),
        2: passed("20270105", "100.00", "100.00", SUM) + accounts_failed(2, "1002", "25200.00", "25100.00")
        + movements_failed(2, "MISSING", "1002", "D00000000002"),
        3: passed("20270106", "0", "100.00", "27450.00") + accounts_failed(1, "1002", "25300.00", "25200.00")
        + movements_failed(2, "DIFFERS", "1001", "D00000000003"),
        4: passed("20270107", "0", "0", SUM) + accounts_failed(2, "1001", "1200.00", "1100.00"),
        5: passed("20270108", "0", "0", SUM) + accounts_failed(2, "1001", "1100.00", "1200.00")
        + movements_failed(3, "REJECT", "1001", "D00000000005"),
    }
    for n, text in bad.items():
        (HERE / f"expected_bkrec_{n}_bad.txt").write_text(text)
    (HERE / "expected_bkrec_4_ok.txt").write_text(passed("20270107", "0", "0", SUM))
