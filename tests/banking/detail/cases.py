"""Errors that compensate each other (BR-R05, BR-R06), base masters: 1001 1,500.00, 1002 25,000.00, 2001 50.00, 3001 1,000.00 = 27,550.00.

20270103 the rules are broken: after the backup the masters are loaded with 3001 active and a limit of 10,000.00 for 1001. A deposit of
         10.00 to the frozen 3001 and a withdrawal of 9,000.00 from 1001 (available 1,500.00 + 500.00) are posted, fee 25.00. Balances
         agree with the movements (R05 passes: 1001 -7,525.00, 3001 1,010.00; after 18,535.00); both movements break a rule. The
         restart, with the right masters, rejects both: no movement.
From 20270104 one transaction is posted each day, then BKFIXV replaces it in WORK.VALID by what was asked for: 100.00 from 1001 to 1002. All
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
         After the restart 1001 1,100.00, 1002 25,400.00.
20270109 the transfer is posted twice under two ids: 1001 900.00 (1,000.00), 1002 25,600.00 (25,500.00): 2 accounts; both movements of the
         second one (sequence 2) are extra. No restart: validation counted two transactions, so the shortened input cannot reconcile
         (BR-R02). The day stays open.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from rec_report import accounts_failed, movements_failed, report  # noqa: E402

SUM = "27550.00"
POSTED = {1: ("20270104", "XFR", "1002", 20000), 2: ("20270105", "XFR", "2001", 10000), 3: ("20270106", "WDL", "", 10000),
          5: ("20270108", "WDL", "", 900000), 6: ("20270109", "XFR", "1002", 10000)}


def card(n, day, kind, to, cents, text, acct="1001"):
    return f"D{n:011d}{day}{kind}{acct:0>10}{to and to.zfill(10):<10}{cents:011d}BR{text}\n"


def passed(day, credits, debits, after):
    return report(day, SUM, credits, debits, after, "PASS", "PASS", "PASS")


if __name__ == "__main__":
    (HERE / "empty.txt").write_text("")
    for n, (day, kind, to, cents) in POSTED.items():
        (HERE / f"posted_{n}.txt").write_text(card(n, day, kind, to, cents, "NOT WHAT WAS ASKED FOR"))
        (HERE / f"asked_{n}.txt").write_text(card(n, day, "XFR", "1002", 10000, "TRANSFER"))
        if n != 6:
            (HERE / f"expected_bkrec_{n}_ok.txt").write_text(passed(day, "100.00", "100.00", SUM))
    base = (HERE.parent / "base/accounts.txt").read_text()
    (HERE / "accounts_shifted.txt").write_text(base.replace("0000000150000", "0000000110000").replace("0000002500000", "0000002540000"))
    with (HERE / "posted_6.txt").open("a") as twice:
        twice.write(card(7, "20270109", "XFR", "1002", 10000, "THE SAME AGAIN"))
    (HERE / "posted_0.txt").write_text(card(8, "20270103", "DEP", "", 1000, "TO A FROZEN ACCOUNT", "3001")
                                       + card(9, "20270103", "WDL", "", 900000, "MORE THAN AVAILABLE"))
    (HERE / "accounts_open.txt").write_text(base.replace("0000000150000000050000", "0000000150000001000000").replace("CF+", "CA+"))
    (HERE / "expected_bkrec_0_ok.txt").write_text(passed("20270103", "0", "0", SUM))
    bad = {
        0: passed("20270103", "10.00", "9025.00", "18535.00") + movements_failed(2, "RULE", "1001", "D00000000009", 2),
        1: passed("20270104", "200.00", "200.00", SUM) + accounts_failed(2, "1001", "1400.00", "1300.00")
        + movements_failed(2, "DIFFERS", "1001", "D00000000001"),
        2: passed("20270105", "100.00", "100.00", SUM) + accounts_failed(2, "1002", "25200.00", "25100.00")
        + movements_failed(2, "MISSING", "1002", "D00000000002"),
        3: passed("20270106", "0", "100.00", "27450.00") + accounts_failed(1, "1002", "25300.00", "25200.00")
        + movements_failed(2, "DIFFERS", "1001", "D00000000003"),
        4: passed("20270107", "0", "0", SUM) + accounts_failed(2, "1001", "1200.00", "1100.00"),
        5: passed("20270108", "0", "0", SUM) + accounts_failed(2, "1001", "1100.00", "1200.00")
        + movements_failed(3, "REJECT", "1001", "D00000000005"),
        6: passed("20270109", "200.00", "200.00", SUM) + accounts_failed(2, "1001", "1000.00", "900.00")
        + movements_failed(2, "EXTRA", "1001", "D00000000007", 2),
    }
    for n, text in bad.items():
        (HERE / f"expected_bkrec_{n}_bad.txt").write_text(text)
    (HERE / "expected_bkrec_4_ok.txt").write_text(passed("20270107", "0", "0", SUM))
