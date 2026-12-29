"""Daily chain with the posting transactions (BR-R01..R04 all pass). Hand derivation:
before = 1500.00 + 25000.00 + 50.00 + 1000.00 = 27550.00 (base masters, taken by BKBKUP)
credits/debits = posting case totals 25300.00 / 29275.00; no interest posted (not month end)
after = 23575.00 + 0.00 - 1000.00 + 1000.00 = 23575.00 = 27550.00 + 25300.00 - 29275.00
BKINT accrues only 2001 (current, -1000.00): R1(1000.00, 0.18) = 0.4931506.. -> 0.493151.
BKEXC lists the BKPOST rejects of the posting case (see the comments in posting/cases.py).
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import exc_report  # noqa: E402
from rec_report import report  # noqa: E402

POSTING = HERE.parent / "posting"
REJECTS = [("P03", 2), ("P01", 6), ("P01", 7), ("P02", 8), ("P02", 9), ("P03", 10), ("P03", 17)]

if __name__ == "__main__":
    (HERE / "expected_bkrec.txt").write_text(report("20270101", "27550.00", "25300.00", "29275.00", "23575.00",
                                                    "PASS", "PASS", "PASS"))
    cards = (POSTING / "transactions.txt").read_text().splitlines()
    (HERE / "expected_bkexc.txt").write_text(
        exc_report.report("20270101", [(reason, seq, cards[seq - 1]) for reason, seq in REJECTS]))
    dump = (POSTING / "expected_dump.txt").read_text().replace(
        "0000002001 ACR +000000000.000000 +000000000.000000", "0000002001 ACR +000000000.000000 +000000000.493151")
    (HERE / "expected_dump.txt").write_text(dump)
