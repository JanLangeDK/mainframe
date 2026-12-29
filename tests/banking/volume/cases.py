"""Volume and interruption test: 200 accounts, 5,000 valid transactions on 20270115 (not month end).

Expected results come from a model of the requirements (docs/banking/REQUIREMENTS.md sections 2, 5, 6, 7) written
independently of the COBOL: posting BR-P01..P05 in input order, daily accrual BR-I01/I02 with R1. Input is
generated from a fixed seed, so files are reproducible. All transactions pass validation by construction; posting
rejects (missing/inactive accounts, insufficient funds) occur naturally.
"""
import random
import sys
from decimal import ROUND_HALF_UP, Decimal as D
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from rec_report import report as rec_report  # noqa: E402

DAY, SEED, N_ACCOUNTS, N_TRANS = "20270115", 20270115, 200, 5000
FEE = D("25.00")


def accounts(rng):
    out = []
    for i in range(N_ACCOUNTS):
        typ = "S" if i % 3 == 2 else "C"
        if i % 23 == 7:
            status = "F"
        elif i % 41 == 9:
            status = "C"
        else:
            status = "A"
        if typ == "S":
            bal, od, cr, odr = D(rng.randrange(0, 5_000_000)) / 100, D(0), D(rng.randrange(500, 4001)) / 100000, D(0)
        else:
            od = D(rng.choice([0, 500, 1000, 2000]))
            bal = D(rng.randrange(-int(od * 100), 2_000_000)) / 100
            cr, odr = D(0), D(rng.choice([15000, 18000, 21000])) / 100000
        out.append({"no": f"{5000001 + i:010d}", "cust": f"{100 + i // 4:08d}", "type": typ, "status": status,
                    "bal": bal, "od": od, "cr": cr, "odr": odr, "acr": D(0), "adr": D(0),
                    "last": "20261201", "fee": "", "open": bal})
    return out


def transactions(rng, accts):
    numbers = [a["no"] for a in accts]
    rows = []
    for n in range(1, N_TRANS + 1):
        typ = rng.choices(["DEP", "WDL", "XFR"], [4, 4, 2])[0]
        acct = rng.choice(numbers) if rng.random() > 0.02 else f"{9000000 + n:010d}"   # 2 % missing accounts
        to = ""
        if typ == "XFR":
            to = rng.choice([x for x in numbers[:50] if x != acct]) if rng.random() > 0.02 else f"{9500000 + n:010d}"
        cents = rng.randrange(1, 50_000) if rng.random() < 0.9 else rng.randrange(50_000, 5_000_001)
        ch = "AT" if typ == "WDL" and cents <= 100_000 and rng.random() < 0.3 else rng.choice(["BR", "ON"])
        rows.append((f"V{n:011d}", typ, acct, to, cents, ch, f"VOLUME {typ} {n}"))
    return rows


def card(tid, typ, acct, to, cents, ch, text):
    c = f"{tid}{DAY}{typ}{acct}{to:<10}{cents:011d}{ch}{text:<24}"
    assert len(c) == 80
    return c.rstrip()


def load_card(a):
    b = a["bal"]
    c = (f"{a['no']}{a['cust']}{a['type']}{a['status']}{'-' if b < 0 else '+'}{int(abs(b) * 100):013d}"
         f"{int(a['od'] * 100):09d}{int(a['cr'] * 100000):05d}{int(a['odr'] * 100000):05d}{0:09d}{0:09d}20261201 ")
    assert len(c) == 80
    return c


def post(accts, rows):
    """BR-P01..P05 in input order. Returns totals and the movements (for history counts)."""
    by_no = {a["no"]: a for a in accts}
    t = {"posted": 0, "rejected": 0, "history": 0, "fees": 0, "credits": D(0), "debits": D(0)}

    def move(a, amount):
        a["bal"] += amount
        a["last"] = DAY
        t["history"] += 1
        t["credits" if amount > 0 else "debits"] += abs(amount)

    for tid, typ, acct, to, cents, ch, text in rows:
        amount, main, dest = D(cents) / 100, by_no.get(acct), by_no.get(to)
        if main is None or (typ == "XFR" and dest is None):
            t["rejected"] += 1; continue                                               # P01
        if main["status"] != "A" or (typ == "XFR" and dest["status"] != "A"):
            t["rejected"] += 1; continue                                               # P02
        limit = main["od"] if main["type"] == "C" else D(0)
        if typ != "DEP" and amount > main["bal"] + limit:
            t["rejected"] += 1; continue                                               # P03
        t["posted"] += 1
        old = main["bal"]
        move(main, amount if typ == "DEP" else -amount)
        if typ != "DEP" and main["type"] == "C" and old >= 0 > main["bal"] and main["fee"] != DAY:
            move(main, -FEE); main["fee"] = DAY; t["fees"] += 1                       # P05
        if typ == "XFR":
            move(dest, amount)
    return t


def r1(bal, rate):
    """R1: daily accrual |balance| * rate / 365, rounded half-up to 6 places."""
    return (abs(bal) * rate / 365).quantize(D("0.000001"), ROUND_HALF_UP)


def accrue(accts):
    """BR-I01 credit interest on savings, BR-I02 overdraft interest on current accounts."""
    for a in accts:
        if a["status"] == "A" and a["type"] == "S" and a["bal"] > 0:
            a["acr"] += r1(a["bal"], a["cr"])
        if a["status"] == "A" and a["type"] == "C" and a["bal"] < 0:
            a["adr"] += r1(a["bal"], a["odr"])


def sign(v, width, places):
    return ("-" if v < 0 else "+") + f"{abs(v):0{width + places + 1}.{places}f}"


def dump(accts):
    lines = []
    for a in accts:
        lines.append(f"{a['no']} {a['cust']} {a['type']}{a['status']} {sign(a['bal'], 11, 2)} {a['od']:010.2f} "
                     f".{int(a['cr'] * 100000):05d} .{int(a['odr'] * 100000):05d} {a['last']} {a['fee']}".rstrip())
        lines.append(f"{a['no']} ACR {sign(a['acr'], 9, 6)} {sign(a['adr'], 9, 6)} {sign(a['open'], 11, 2)}")
    for c in sorted({a["cust"] for a in accts}):
        lines += [f"{c} A CUSTOMER {c}", f"{c}   {int(c)} VOLUME STREET", c, c]
    return lines


def summary(title, counts, money):
    cnt = lambda label, n: label.ljust(20) + f"{n:,}".rjust(9)
    amt = lambda label, v: label.ljust(20) + ("-" if v < 0 else " ") + f"{abs(v):,.2f}".rjust(20)
    return "\n".join([title] + [cnt(*c) for c in counts] + [amt(*m) for m in money]) + "\n"


if __name__ == "__main__":
    rng = random.Random(SEED)
    accts = accounts(rng)
    rows = transactions(rng, accts)
    (HERE / "accounts.txt").write_text("\n".join(load_card(a) for a in accts) + "\n")
    (HERE / "customers.txt").write_text("".join(f"1{c}ACUSTOMER {c}\n2{c}1{int(c)} VOLUME STREET\n"
                                                for c in sorted({a["cust"] for a in accts})))
    (HERE / "transactions.txt").write_text("\n".join(card(*r) for r in rows) + "\n")
    before = sum(a["bal"] for a in accts)
    total = sum(D(r[4]) for r in rows) / 100
    (HERE / "expected_bkval.txt").write_text(summary(f"BKVAL VALIDATION  BUSINESS DATE {DAY}",
        [("RECORDS READ", N_TRANS), ("VALID", N_TRANS), ("REJECTED", 0)], [("VALID AMOUNT", total)]))
    t = post(accts, rows)
    (HERE / "expected_bkpost.txt").write_text(summary(f"BKPOST POSTING    BUSINESS DATE {DAY}",
        [("POSTED", t["posted"]), ("REJECTED", t["rejected"]), ("HISTORY RECORDS", t["history"]),
         ("OVERDRAFT FEES", t["fees"])], [("CREDITS", t["credits"]), ("DEBITS", t["debits"])]))
    accrue(accts)
    after = sum(a["bal"] for a in accts)
    assert after == before + t["credits"] - t["debits"]
    (HERE / "expected_bkrec.txt").write_text(rec_report(DAY, f"{before}", f"{t['credits']}", f"{t['debits']}",
                                                        f"{after}", "PASS", "PASS", "PASS"))
    (HERE / "expected_dump.txt").write_text("\n".join(dump(accts)) + "\n")
    print(t, before, after)
