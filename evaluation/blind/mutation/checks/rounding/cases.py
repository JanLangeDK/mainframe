"""Rounding case (BR-I01..I03, R1, R2). 20270130 accrues only, 20270131 (month end) accrues and capitalises.

Hand derivation. With the balance in cents C and the rate in units of 0.00001 R, one day's accrual in millionths is
  C/100 x R/100000 / 365 x 1000000 = C x R / 3650.
R1 limit (half a millionth), column "day":
  5001 366824 x 1 / 3650 = 100.4997 -> 100      5011 122274 x 3 = 366822 / 3650 = 100.4992 -> 100
  5002 366825 x 1 / 3650 = 100.5    -> 101      5012 122275 x 3 = 366825 / 3650 = 100.5    -> 101
  5003 366826 x 1 / 3650 = 100.5003 -> 101      5013 122276 x 3 = 366828 / 3650 = 100.5008 -> 101
  5004 500000005 x 365 / 3650 = 50000000.5 -> 50000001 (large balance: no digit may be lost on the way)
  5014 300000005 x 365 / 3650 = 30000000.5 -> 30000001
  5005..5007, 5015..5017: 36500 x 1 / 3650 = 10 exactly
The whole parts 100, 50000000 and 30000000 are even, so half-to-even would give another result than half-up.
R2 limit (half a cent = 5000 millionths), start + 2 x day:
  4799 + 200 = 4999 -> 0.00 (not posted, discarded +4999)      4798 + 202 = 5000 -> 0.01 (-5000)
  4799 + 202 = 5001 -> 0.01 (-4999)
  124979 + 20 = 124999 -> 0.12 (+4999)   124980 + 20 = 125000 -> 0.13 (-5000)   124981 + 20 = 125001 -> 0.13 (-4999)
  2 x 50000001 = 100000002 -> 100.00 (+2)    2 x 30000001 = 60000002 -> 60.00 (+2)
5018 is frozen with 5000 millionths: neither accrued nor capitalised.
Totals of the month end:
  INT 0.01 + 0.01 + 100.00 + 0.12 + 0.13 + 0.13 = 100.40     ODI the same with 60.00 = 60.40
  discarded per side 4999 - 5000 - 4999 + 2 + 4999 - 5000 - 4999 = -9998, both sides -19996 = -0.019996
  before: savings 11004.75 + 5000000.05 + 1095.00 = 5012099.80; current 3668.25 + 3000000.05 + 1095.00 = 3004763.30;
  frozen 3668.25: 5012099.80 - 3004763.30 + 3668.25 = 2011004.75; after + 100.40 - 60.40 = 2011044.75
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = next(p for p in HERE.parents if (p / "CLAUDE.md").exists())
sys.path.insert(0, str(REPO / "tests" / "banking"))
from rec_report import report as bkrec, signed  # noqa: E402

DAY1, DAY2 = "20270130", "20270131"
# account, type, status, balance (cents), limit (cents), rate, start, day (millionths), capitalised, new balance (cents)
ACCOUNTS = [
    (5001, "S", "A", 366824, 0, 1, 4799, 100, 0, 366824),
    (5002, "S", "A", 366825, 0, 1, 4798, 101, 1, 366826),
    (5003, "S", "A", 366826, 0, 1, 4799, 101, 1, 366827),
    (5004, "S", "A", 500000005, 0, 365, 0, 50000001, 10000, 500010005),
    (5005, "S", "A", 36500, 0, 1, 124979, 10, 12, 36512),
    (5006, "S", "A", 36500, 0, 1, 124980, 10, 13, 36513),
    (5007, "S", "A", 36500, 0, 1, 124981, 10, 13, 36513),
    (5011, "C", "A", -122274, 500000, 3, 4799, 100, 0, -122274),
    (5012, "C", "A", -122275, 500000, 3, 4798, 101, 1, -122276),
    (5013, "C", "A", -122276, 500000, 3, 4799, 101, 1, -122277),
    (5014, "C", "A", -300000005, 400000000, 365, 0, 30000001, 6000, -300006005),
    (5015, "C", "A", -36500, 500000, 1, 124979, 10, 12, -36512),
    (5016, "C", "A", -36500, 500000, 1, 124980, 10, 13, -36513),
    (5017, "C", "A", -36500, 500000, 1, 124981, 10, 13, -36513),
    (5018, "S", "F", 366825, 0, 1, 5000, 0, 0, 366825),
]


def sides(typ, value):
    """(credit, debit): the rate or accrual belongs to the credit side of savings, the debit side of current accounts."""
    return (value, 0) if typ == "S" else (0, value)


def fixed(value, width, places):
    return ("-" if value < 0 else "+") + f"{abs(value) // 10**places:0{width}d}.{abs(value) % 10**places:0{places}d}"


def card(no, typ, status, balance, limit, rate, start, *_):
    (cr, dr), (acr, adr) = sides(typ, rate), sides(typ, start)
    return (f"{no:010d}00000005{typ}{status}{'-' if balance < 0 else '+'}{abs(balance):013d}{limit:09d}"
            f"{cr:05d}{dr:05d}{acr:09d}{adr:09d}20261201 ")


def dump(month_end):
    lines = []
    for no, typ, status, balance, limit, rate, start, day, cap, new in ACCOUNTS:
        cr, dr = sides(typ, rate)
        accrued = start + day if status == "F" or not month_end else 0
        acr, adr = sides(typ, accrued)
        shown = new if month_end else balance  # BKSTM sets the opening balance to the closing one (BR-S01)
        last = DAY2 if month_end and cap else "20261201"
        lines += [f"{no:010d} 00000005 {typ}{status} {fixed(shown, 11, 2)} {fixed(limit, 7, 2)[1:]} "
                  f".{cr:05d} .{dr:05d} {last}",
                  f"{no:010d} ACR {fixed(acr, 9, 6)} {fixed(adr, 9, 6)} {fixed(shown, 11, 2)}"]
    return lines + ["00000005 A EDDA ROUNDING", "00000005   5 HALF CENT ROAD", "00000005", "00000005"]


def bkint(day, month_end, history, credit, debit, discarded):
    counts = [("ACCOUNTS READ", 15), ("ACCRUED", 14), ("HISTORY RECORDS", history)]
    return [f"BKINT INTEREST    BUSINESS DATE {day}  MONTH END {month_end}",
            *(f"{label:<20}{n:>9,}" for label, n in counts),
            "CREDIT INTEREST".ljust(20) + signed(credit, 2, 20), "DEBIT INTEREST".ljust(20) + signed(debit, 2, 20),
            "DISCARDED SUB-CENT".ljust(20) + signed(discarded, 6, 16)]


def history():
    kinds = {"S": (1, "INT", 1, "CREDIT INTEREST"), "C": (2, "ODI", -1, "OVERDRAFT INTEREST")}
    lines = []
    for no, typ, _, _, _, _, _, _, cap, new in ACCOUNTS:
        if cap:
            leg, kind, sign, text = kinds[typ]
            lines.append(f"{DAY2} 999999 {leg} {no:010d} {kind} {fixed(sign * cap, 9, 2)} {fixed(new, 11, 2)} "
                         f"INTEREST     {text}")
    return lines


def check_table():
    """The hand-written columns against the rules, in whole numbers (half-up: add half, cut)."""
    for no, typ, status, balance, _, rate, start, day, cap, new in ACCOUNTS:
        if status == "A":
            assert day == (abs(balance) * rate + 1825) // 3650, no
            assert cap == (start + 2 * day + 5000) // 10000, no
            assert new == balance + (cap if typ == "S" else -cap), no


def write(name, lines):
    (HERE / name).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    check_table()
    write("accounts.txt", [card(*a) for a in ACCOUNTS])
    write("customers.txt", ["100000005AEDDA ROUNDING", "2000000051" + "5 HALF CENT ROAD"])
    write(f"expected_bkint_{DAY1}.txt", bkint(DAY1, "N", 0, "0", "0", "0"))
    write(f"expected_bkint_{DAY2}.txt", bkint(DAY2, "Y", 12, "100.40", "60.40", "-0.019996"))
    write(f"expected_dump_{DAY1}.txt", dump(False))
    write(f"expected_dump_{DAY2}.txt", dump(True))
    write(f"expected_history_{DAY2}.txt", history())
    passed = ["PASS"] * 3
    (HERE / f"expected_bkrec_{DAY1}.txt").write_text(
        bkrec(DAY1, "2011004.75", "0.00", "0.00", "2011004.75", *passed))
    (HERE / f"expected_bkrec_{DAY2}.txt").write_text(
        bkrec(DAY2, "2011004.75", "100.40", "60.40", "2011044.75", *passed, "-0.019996"))
