"""Validation case (BR-V01..V08, BR-E01). transactions.txt is hand-written; this writes expected_bkexc.txt.
Reject reason per card (sequence = line number), hand-derived from the requirements:
BKVAL rejects 13 cards; cards 1, 12 and 15 are valid and go to BKPOST, which rejects 15
(1001 holds 1500.00 + 100.00 + 500.00 OD, less 1000.00 ATM: 50000.00 transfer exceeds available -> P03).
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from exc_report import report  # noqa: E402

REJECTS = [
    ("V01", 2),   # blank transaction id
    ("V02", 3),   # 20270102 is not the business date
    ("V03", 4),   # type PAY
    ("V04", 5),   # non-numeric account
    ("V05", 6),   # transfer to itself
    ("V05", 7),   # deposit with a to-account
    ("V06", 8),   # zero amount
    ("V06", 9),   # 50000.01 over the limit
    ("V07", 10),  # channel XX
    ("V07", 11),  # ATM 1000.01 over the ATM limit
    ("V08", 13),  # duplicate of valid card 1
    ("V08", 14),  # duplicate of rejected card 3
    ("P03", 15),  # passes BKVAL, insufficient funds in BKPOST
    ("V03", 16),  # duplicate id of 4, but the type check comes first
]

if __name__ == "__main__":
    cards = (HERE / "transactions.txt").read_text().splitlines()
    (HERE / "expected_bkexc.txt").write_text(report("20270101", [(r, seq, cards[seq - 1]) for r, seq in REJECTS]))
