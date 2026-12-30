"""Boundary values (docs/reviews plan 09, open point L5 of phase F): smallest and zero amounts, dates and accounts that are no numbers, a balance
of exactly zero, and the end of February in a leap year. Derived by hand from the requirements.

20280228: 1 DEP 1001 0.01 -> 1500.01. 11 WDL 1001 1500.01 -> 0.00: not below zero, so no fee (BR-P05). The other ten cards are rejected.
          Interest: 1002 R1(25000, .025) = 625/365 = 1.7123287.. -> 1.712329 (365 days also in a leap year). 1001 is 0.00: nothing.
20280301: refused, because February 2028 has 29 days (BR-O07).
20280229: no transactions. Month end: 1002 accrues 1.712329 -> 3.424658, INT 3.42 -> 25003.42.
Statements: 1001 has movements although its balance is zero; 1002, 2001 and 3001 have a balance (BR-S01).
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "statement")]
import cases as statement  # noqa: E402
from exc_report import report  # noqa: E402

DAY = "20280228"
ZERO = "0000000000"
CARDS = [  # id, date, type, account, to-account, amount, channel, text, reject reason
    (1, DAY, "DEP", "0000001001", "", "00000000001", "BR", "SMALLEST AMOUNT", None),
    (2, "2028022A", "DEP", "0000001001", "", "00000000100", "BR", "DATE WITH A LETTER", "V02"),
    (3, "", "DEP", "0000001001", "", "00000000100", "BR", "NO DATE", "V02"),
    (4, DAY, "DEP", ZERO, "", "00000000100", "BR", "ACCOUNT ALL ZEROS", "V04"),
    (5, DAY, "DEP", "", "", "00000000100", "BR", "NO ACCOUNT", "V04"),
    (6, DAY, "XFR", "0000001001", ZERO, "00000000100", "BR", "TO-ACCOUNT ALL ZEROS", "V05"),
    (7, DAY, "XFR", "0000001001", "", "00000000100", "BR", "NO TO-ACCOUNT", "V05"),
    (8, DAY, "DEP", "0000001001", "", "00000A00000", "BR", "AMOUNT WITH A LETTER", "V06"),
    (9, DAY, "DEP", "0000001001", "", "0000000010A", "BR", "LETTER AS LAST DIGIT", "V06"),  # in EBCDIC also a signed 1
    (10, DAY, "DEP", "0000001001", "", "", "BR", "NO AMOUNT", "V06"),
    (11, DAY, "WDL", "0000001001", "", "00000150001", "BR", "BALANCE EXACTLY ZERO", None),
    (12, DAY, "WDL", "0000001001", "", "00000000000", "AT", "ZERO AT THE ATM", "V06"),
]


def card(n, day, kind, acct, to, amount, channel, text, _):
    return f"L{n:011d}{day:<8}{kind}{acct:<10}{to:<10}{amount:<11}{channel}{text:<24}".rstrip()


def statements():
    statement.MOVES = {
        "1001": ("1500.00", [(DAY, 1, "DEP", "L00000000001", "SMALLEST AMOUNT", "0.01", "1500.01"),
                             (DAY, 11, "WDL", "L00000000011", "BALANCE EXACTLY ZERO", "-1500.01", "0.00")]),
        "1002": ("25000.00", [("20280229", 999999, "INT", "INTEREST", "CREDIT INTEREST", "3.42", "25003.42")]),
        "2001": ("50.00", []), "3001": ("1000.00", [])}
    return statement.statement_report().replace("202701", "202802")


def dump():
    return "\n".join([
        "0000001001 00000001 CA +00000000000.00 0000500.00 .00000 .18000 20280228",
        statement.acr("1001", "+00000000000.00"),
        "0000001002 00000001 SA +00000025003.42 0000000.00 .02500 .00000 20280229",
        statement.acr("1002", "+00000025003.42"),
        "0000002001 00000002 CA +00000000050.00 0001000.00 .00000 .18000 20261201",
        statement.acr("2001", "+00000000050.00"),
        "0000003001 00000003 CF +00000001000.00 0000000.00 .00000 .18000 20261201",
        statement.acr("3001", "+00000001000.00"),
        *(HERE.parent / "posting" / "expected_dump.txt").read_text().splitlines()[8:]]) + "\n"


if __name__ == "__main__":
    cards = [card(*c) for c in CARDS]
    (HERE / "transactions.txt").write_text("\n".join(cards) + "\n")
    (HERE / "expected_bkval.txt").write_text(f"BKVAL VALIDATION  BUSINESS DATE {DAY}\nRECORDS READ               12\nVALID                       2\n"
                                             "REJECTED                   10\nVALID AMOUNT                     1,500.02\n")
    (HERE / "expected_bkexc.txt").write_text(report(DAY, [(c[-1], c[0], line) for c, line in zip(CARDS, cards) if c[-1]]))
    (HERE / "expected_refused.txt").write_text("BKVAL REFUSED: A MONTH END WOULD BE SKIPPED: SEE BR-O07\n"
                                               f"DATE 20280301 LAST COMPLETED {DAY} IN PROGRESS\n")
    (HERE / "expected_bkstm.txt").write_text(statements())
    (HERE / "expected_dump.txt").write_text(dump())
