"""Exactly once (BR-V08, BR-O02, BR-O05). All expected values are written by hand below.

Start: 6001 current 1000.00, limit 500.00 | 6002 savings 2000.00 at 0.01825 | 6003 current 100.00, limit 300.00, 0.03650.

20270330, sequence = line:
   1 A   DEP 6001 100.00            6001 1100.00
   2 A   the same card again        V08
   3 B   XFR 6002 -> 6001 200.00    6002 1800.00, 6001 1300.00
   4 C   WDL 6003 150.00            6003 -50.00, fee 25.00: -75.00
   5 B   the same card, not next to it   V08
   6 D   DEP 6001 0.00              V06
   7 D   DEP 6001 10.00             V08: the first one counts although it was rejected
   8 E   WDL 6003 500.00            valid; available -75.00 + 300.00 = 225.00: P03
   9 E   WDL 6003 5.00              V08: also when the first one is rejected in posting
  10 C   DEP 6002 1.00              V08: only the id counts, not the content
  11 A   DEP 6001 100.00            V08: third time
  12 T0000000001 (11 characters)    another id: 6002 1810.00
  13 U00000000001                   another id: 6002 1830.00
  read 13, rejected 7 (2 5 6 7 9 10 11), valid 6: 100 + 200 + 150 + 500 + 10 + 20 = 980.00
  posted 5, rejected 1, history 7 (transfer 2, fee 1); credits 100 + 200 + 10 + 20 = 330.00;
  debits 200 + 150 + 25 = 375.00; balances 3100.00 -> 1300.00 + 1830.00 - 75.00 = 3055.00
  interest 6002: 1830.00 x 0.01825 / 365 = 1830.00 x 0.00005 = 0.091500
           6003:   75.00 x 0.03650 / 365 =   75.00 x 0.0001  = 0.007500
20270331 (month end):
   1 A   DEP 6001 100.00            the id is new on this day: 6001 1400.00
   2 C   WDL 6003 100.00            available 225.00; 6003 -175.00, no fee (it was below 0 before)
   3 A   the same card again        V08
   4 F   DEP 6003 25.00             6003 -150.00
  read 4, valid 3 (225.00), rejected 1; posted 3, history 3, credits 125.00, debits 100.00
  interest 6002: 0.091500 + 0.091500 = 0.183000 -> INT 0.18 (+0.003000): 1830.18
           6003: 150.00 x 0.0001 = 0.015000 + 0.007500 = 0.022500 -> ODI 0.02 (+0.002500): -150.02
  discarded 0.005500; credits 125.18, debits 100.02;
  balances 3055.00 -> 1400.00 + 1830.18 - 150.02 = 3080.16 = 3055.00 + 125.18 - 100.02
Any second effect would show: a posting or an accrual more changes balances, accruals, history or totals.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = next(p for p in HERE.parents if (p / "CLAUDE.md").exists())
sys.path.insert(0, str(REPO / "tests" / "banking"))
from exc_report import report as bkexc  # noqa: E402
from rec_report import report as bkrec, signed  # noqa: E402

DAY1, DAY2 = "20270330", "20270331"
A, B, C, D, E, F = (f"T{n:011d}" for n in range(1, 7))


def card(day, tran_id, typ, account, to, cents, text):
    return f"{tran_id:<12}{day}{typ}{account:010d}{to:<10}{cents:011d}BR{text}"


FIRST = [
    card(DAY1, A, "DEP", 6001, "", 10000, "DEPOSIT"),
    card(DAY1, A, "DEP", 6001, "", 10000, "DEPOSIT"),
    card(DAY1, B, "XFR", 6002, "0000006001", 20000, "TRANSFER"),
    card(DAY1, C, "WDL", 6003, "", 15000, "WITHDRAWAL"),
    card(DAY1, B, "XFR", 6002, "0000006001", 20000, "TRANSFER"),
    card(DAY1, D, "DEP", 6001, "", 0, "ZERO"),
    card(DAY1, D, "DEP", 6001, "", 1000, "ZERO CORRECTED"),
    card(DAY1, E, "WDL", 6003, "", 50000, "TOO MUCH"),
    card(DAY1, E, "WDL", 6003, "", 500, "LESS"),
    card(DAY1, C, "DEP", 6002, "", 100, "OTHER CONTENT"),
    card(DAY1, A, "DEP", 6001, "", 10000, "THIRD TIME"),
    card(DAY1, "T0000000001", "DEP", 6002, "", 1000, "SHORTER ID"),
    card(DAY1, "U00000000001", "DEP", 6002, "", 2000, "OTHER LETTER"),
]
SECOND = [
    card(DAY2, A, "DEP", 6001, "", 10000, "DEPOSIT"),
    card(DAY2, C, "WDL", 6003, "", 10000, "WITHDRAWAL"),
    card(DAY2, A, "DEP", 6001, "", 10000, "DEPOSIT"),
    card(DAY2, F, "DEP", 6003, "", 2500, "BACK"),
]
REJECTS = [("V08", 2), ("V08", 5), ("V06", 6), ("V08", 7), ("P03", 8), ("V08", 9), ("V08", 10), ("V08", 11)]
HISTORY1 = """\
20270330 000001 1 0000006001 DEP +000000100.00 +00000001100.00 T00000000001 DEPOSIT
20270330 000003 1 0000006002 XFO -000000200.00 +00000001800.00 T00000000002 TRANSFER
20270330 000003 2 0000006001 XFI +000000200.00 +00000001300.00 T00000000002 TRANSFER
20270330 000004 1 0000006003 WDL -000000150.00 -00000000050.00 T00000000003 WITHDRAWAL
20270330 000004 3 0000006003 FEE -000000025.00 -00000000075.00 T00000000003 WITHDRAWAL
20270330 000012 1 0000006002 DEP +000000010.00 +00000001810.00 T0000000001  SHORTER ID
20270330 000013 1 0000006002 DEP +000000020.00 +00000001830.00 U00000000001 OTHER LETTER
"""
HISTORY2 = """\
20270331 000001 1 0000006001 DEP +000000100.00 +00000001400.00 T00000000001 DEPOSIT
20270331 000002 1 0000006003 WDL -000000100.00 -00000000175.00 T00000000003 WITHDRAWAL
20270331 000004 1 0000006003 DEP +000000025.00 -00000000150.00 T00000000006 BACK
20270331 999999 1 0000006002 INT +000000000.18 +00000001830.18 INTEREST     CREDIT INTEREST
20270331 999999 2 0000006003 ODI -000000000.02 -00000000150.02 INTEREST     OVERDRAFT INTEREST
"""
CUSTOMER = """\
00000006 A FINN ONCE
00000006   6 SINGLE STREET
00000006
00000006
"""
DUMP1 = """\
0000006001 00000006 CA +00000001300.00 0000500.00 .00000 .00000 20270330
0000006001 ACR +000000000.000000 +000000000.000000 +00000001000.00
0000006002 00000006 SA +00000001830.00 0000000.00 .01825 .00000 20270330
0000006002 ACR +000000000.091500 +000000000.000000 +00000002000.00
0000006003 00000006 CA -00000000075.00 0000300.00 .00000 .03650 20270330 20270330
0000006003 ACR +000000000.000000 +000000000.007500 +00000000100.00
""" + CUSTOMER
DUMP2 = """\
0000006001 00000006 CA +00000001400.00 0000500.00 .00000 .00000 20270331
0000006001 ACR +000000000.000000 +000000000.000000 +00000001400.00
0000006002 00000006 SA +00000001830.18 0000000.00 .01825 .00000 20270331
0000006002 ACR +000000000.000000 +000000000.000000 +00000001830.18
0000006003 00000006 CA -00000000150.02 0000300.00 .00000 .03650 20270331 20270330
0000006003 ACR +000000000.000000 +000000000.000000 -00000000150.02
""" + CUSTOMER
ACCOUNTS = """\
000000600100000006CA+0000000100000000050000000000000000000000000000000020261201
000000600200000006SA+0000000200000000000000018250000000000000000000000020261201
000000600300000006CA+0000000010000000030000000000365000000000000000000020261201
"""


def counts(*rows):
    return "".join(f"{label:<20}{n:>9,}\n" for label, n in rows)


def money(*rows):
    return "".join(label.ljust(20) + signed(v, 2, 20) + "\n" for label, v in rows)


def bkval(day, read, valid, rejected, amount):
    return (f"BKVAL VALIDATION  BUSINESS DATE {day}\n"
            + counts(("RECORDS READ", read), ("VALID", valid), ("REJECTED", rejected)) + money(("VALID AMOUNT", amount)))


def bkpost(day, posted, rejected, history, fees, credits, debits):
    return (f"BKPOST POSTING    BUSINESS DATE {day}\n"
            + counts(("POSTED", posted), ("REJECTED", rejected), ("HISTORY RECORDS", history), ("OVERDRAFT FEES", fees))
            + money(("CREDITS", credits), ("DEBITS", debits)))


def bkint(day, month_end, history, credit, debit, discarded):
    return (f"BKINT INTEREST    BUSINESS DATE {day}  MONTH END {month_end}\n"
            + counts(("ACCOUNTS READ", 3), ("ACCRUED", 2), ("HISTORY RECORDS", history))
            + money(("CREDIT INTEREST", credit), ("DEBIT INTEREST", debit))
            + "DISCARDED SUB-CENT".ljust(20) + signed(discarded, 6, 16) + "\n")


def refused(day, last):
    return f"BKVAL REFUSED: NOT AFTER LAST COMPLETED DATE\nDATE {day} LAST COMPLETED {last} IN PROGRESS\n"


FILES = {
    "accounts.txt": ACCOUNTS,
    "customers.txt": "100000006AFINN ONCE\n20000000616 SINGLE STREET\n",
    f"transactions_{DAY1}.txt": "\n".join(FIRST) + "\n",
    f"transactions_{DAY2}.txt": "\n".join(SECOND) + "\n",
    f"expected_bkval_{DAY1}.txt": bkval(DAY1, 13, 6, 7, "980.00"),
    f"expected_bkval_{DAY2}.txt": bkval(DAY2, 4, 3, 1, "225.00"),
    f"expected_bkpost_{DAY1}.txt": bkpost(DAY1, 5, 1, 7, 1, "330.00", "375.00"),
    f"expected_bkpost_{DAY2}.txt": bkpost(DAY2, 3, 0, 3, 0, "125.00", "100.00"),
    f"expected_bkint_{DAY1}.txt": bkint(DAY1, "N", 0, "0", "0", "0"),
    f"expected_bkint_{DAY2}.txt": bkint(DAY2, "Y", 2, "0.18", "0.02", "0.005500"),
    f"expected_bkrec_{DAY1}.txt": bkrec(DAY1, "3100.00", "330.00", "375.00", "3055.00", "PASS", "PASS", "PASS"),
    f"expected_bkrec_{DAY2}.txt": bkrec(DAY2, "3055.00", "125.18", "100.02", "3080.16", "PASS", "PASS", "PASS",
                                        "0.005500"),
    f"expected_bkexc_{DAY1}.txt": bkexc(DAY1, [(reason, seq, FIRST[seq - 1]) for reason, seq in REJECTS]),
    f"expected_bkexc_{DAY2}.txt": bkexc(DAY2, [("V08", 3, SECOND[2])]),
    f"expected_dump_{DAY1}.txt": DUMP1,
    f"expected_dump_{DAY2}.txt": DUMP2,
    f"expected_history_{DAY1}.txt": HISTORY1,
    "expected_history_all.txt": HISTORY2 + HISTORY1,  # newest generation first
    f"expected_refused_{DAY1}.txt": refused(DAY1, DAY1),
    f"expected_refused_{DAY2}.txt": refused(DAY2, DAY2),
    "expected_refused_earlier.txt": refused(DAY1, DAY2),
}

if __name__ == "__main__":
    for name, text in FILES.items():
        (HERE / name).write_text(text)
