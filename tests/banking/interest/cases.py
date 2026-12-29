"""Interest test (BR-I01..I03, R1, R2). Two business days without transactions: 20270130 (accrual only) and
20270131 (month end: accrual, then capitalisation). Writes accounts.txt and expected_*.txt.

Expected values are computed from the requirements text with exact Decimal arithmetic, independently of the
COBOL programs: R1 accrual = round_half_up(|balance| x rate / 365, 6), R2 capitalised = round_half_up(acc, 2).
"""
from decimal import ROUND_HALF_UP, Decimal as D
from pathlib import Path

HERE = Path(__file__).parent
# no, cust, type, status, balance, od limit, credit rate, od rate, acc cr, acc dr  - why it is here
ACCOUNTS = [
    ("4001", "4", "S", "A", "10000.00", "0", "0.025", "0", "0", "0"),        # 0.6849315.. -> half-up 0.684932
    ("4002", "4", "S", "A", "1234.56", "0", "0.0175", "0", "0", "0"),        # 0.0591912.. -> 0.059191
    ("4003", "4", "C", "A", "-500.00", "1000.00", "0", "0.18", "0", "0"),    # overdraft interest 0.246575
    ("4004", "4", "S", "F", "5000.00", "0", "0.03", "0", "0.123456", "0"),   # frozen: accrual kept, no capitalisation
    ("4005", "4", "S", "A", "0.00", "0", "0.025", "0", "0", "0"),            # balance 0: no accrual
    ("4006", "4", "C", "A", "100.00", "1000.00", "0", "0.18", "0", "0"),     # current in credit: no accrual
    ("4007", "4", "S", "A", "3650.00", "0", "0.01", "0", "1.234995", "0"),   # exact 0.1/day; cap 1.43, rem +0.004995
    ("4008", "4", "S", "A", "365.00", "0", "0.00001", "0", "0.004999", "0"), # tiny accrual; cap 0.01, rem negative
    ("4009", "4", "S", "A", "3650.00", "0", "0.00001", "0", "0.0048", "0"),  # reaches exactly 0.005000 -> 0.01
    ("4010", "4", "C", "A", "-0.01", "1000.00", "0", "0.18", "0", "0.004"),  # 0.000005 accrual; ODI 0.00 not posted
]
DAYS = ["20270130", "20270131"]


def r1(balance, rate):
    return (abs(D(balance)) * D(rate) / 365).quantize(D("0.000001"), ROUND_HALF_UP)


def simulate():
    """Per day: (accounts after, history records, totals). History records only for non-zero amounts."""
    accts = {a[0]: {"type": a[2], "status": a[3], "bal": D(a[4]), "cr": D(a[6]), "odr": D(a[7]),
                    "acr": D(a[8]), "adr": D(a[9]), "last": "20261201"} for a in ACCOUNTS}
    days = []
    for day in DAYS:
        hist, accrued, rem = [], 0, D(0)
        for no, a in accts.items():
            if a["status"] != "A":
                continue
            if a["type"] == "S" and a["bal"] > 0:
                a["acr"] += r1(a["bal"], a["cr"]); accrued += 1
            if a["type"] == "C" and a["bal"] < 0:
                a["adr"] += r1(a["bal"], a["odr"]); accrued += 1
            if day == "20270131":
                i, o = (x.quantize(D("0.01"), ROUND_HALF_UP) for x in (a["acr"], a["adr"]))
                rem += a["acr"] - i + a["adr"] - o
                a["bal"] += i - o
                if i:
                    hist.append((no, "1", "INT", i, a["bal"] + o, "CREDIT INTEREST")); a["last"] = day
                if o:
                    hist.append((no, "2", "ODI", -o, a["bal"], "OVERDRAFT INTEREST")); a["last"] = day
                a["acr"] = a["adr"] = D(0)
        days.append(({k: dict(v) for k, v in accts.items()}, hist, accrued, rem))
    return days


def card(no, cust, typ, st, bal, od, cr, odr, acr, adr):
    b = D(bal)
    c = (f"{no:0>10}{cust:0>8}{typ}{st}{'-' if b < 0 else '+'}{int(abs(b) * 100):013d}{int(D(od) * 100):09d}"
         f"{int(D(cr) * 100000):05d}{int(D(odr) * 100000):05d}{int(D(acr) * 10**6):09d}{int(D(adr) * 10**6):09d}"
         "20261201 ")
    assert len(c) == 80, len(c)
    return c


def sign(v, width, places):
    return ("-" if v < 0 else "+") + f"{abs(v):0{width + places + 1}.{places}f}"


def dump(accts, opening):
    lines = []
    for no, a in accts.items():
        rates = f".{int(a['cr'] * 100000):05d} .{int(a['odr'] * 100000):05d}"
        od = next(D(x[5]) for x in ACCOUNTS if x[0] == no)
        lines.append(f"{no:0>10} {'4':0>8} {a['type']}{a['status']} {sign(a['bal'], 11, 2)} {od:010.2f} {rates} "
                     f"{a['last']}")
        lines.append(f"{no:0>10} ACR {sign(a['acr'], 9, 6)} {sign(a['adr'], 9, 6)} {sign(opening[no], 11, 2)}")
    return lines + ["00000004 A DORA TESTCASE", "00000004   1 INTEREST ROAD", "00000004", "00000004"]


def report(day, me, accrued, hist, rem):
    cnt = lambda label, n: label.ljust(20) + f"{n:,}".rjust(9)
    # PIC -Z,ZZZ,ZZZ,ZZZ,ZZ9.99 / -Z,ZZZ,ZZ9.999999: one leading '-' is a fixed sign in the first column
    money = lambda label, v: label.ljust(20) + ("-" if v < 0 else " ") + f"{abs(v):,.2f}".rjust(20)
    i = sum((h[3] for h in hist if h[2] == "INT"), D(0)); o = -sum((h[3] for h in hist if h[2] == "ODI"), D(0))
    r = ("-" if rem < 0 else " ") + f"{abs(rem):,.6f}".rjust(16)
    return [f"BKINT INTEREST    BUSINESS DATE {day}  MONTH END {me}", cnt("ACCOUNTS READ", len(ACCOUNTS)),
            cnt("ACCRUED", accrued), cnt("HISTORY RECORDS", len(hist)), money("CREDIT INTEREST", i),
            money("DEBIT INTEREST", o), "DISCARDED SUB-CENT".ljust(20) + r.rjust(17)]


if __name__ == "__main__":
    (HERE / "accounts.txt").write_text("\n".join(card(*a) for a in ACCOUNTS) + "\n")
    (HERE / "customers.txt").write_text("100000004ADORA TESTCASE\n20000000411 INTEREST ROAD\n")
    opening = {a[0]: D(a[4]) for a in ACCOUNTS}
    for day, (accts, hist, accrued, rem) in zip(DAYS, simulate()):
        me = "Y" if day.endswith("31") else "N"
        (HERE / f"expected_bkint_{day}.txt").write_text("\n".join(report(day, me, accrued, hist, rem)) + "\n")
        # month end: BKSTM sets each statement opening balance to the closing (= master) balance (BR-S01)
        stmt_open = {no: a["bal"] for no, a in accts.items()} if me == "Y" else opening
        (HERE / f"expected_dump_{day}.txt").write_text("\n".join(dump(accts, stmt_open)) + "\n")
        if hist:
            (HERE / f"expected_history_{day}.txt").write_text("\n".join(
                f"{day} 999999 {leg} {no:0>10} {t} {sign(amt, 9, 2)} {sign(bal, 11, 2)} INTEREST     {text}"
                for no, leg, t, amt, bal, text in hist) + "\n")
