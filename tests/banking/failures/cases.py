"""Failure paths (Phase C QA finding M2), base masters, all expected values hand-derived from REQUIREMENTS.md.

Dates (BKDATE: month end uses the same days-in-month as validity): 20000229 valid (divisible by 400),
20280229 valid (by 4), 20290229 invalid, 21000229 invalid (by 100, not by 400) -> BKVAL refuses, RC 16.

20270131 (month end). One card: DEP 1001 100.00. BKPOST again without a restore: refused (BR-O05), nothing changes.
  After BKINT the start data is loaded over the masters by mistake: 1001 is 1500.00 again, 1002 25000.00.
  Interest: 1002 SA 25000.00 x .025 / 365 = 1.7123287.. -> 1.712329 (R1); month end INT 1.71 (R2),
  discarded +0.002329. 1001 and 2001 have positive balances and no credit rate; 3001 frozen: no interest.
  BKREC: before 27,550.00 (1500 + 25000 + 50 + 1000), credits 100.00 + 1.71 = 101.71, after 27,550.00 != 27,651.71
  -> R01 FAIL, R05: 1001 (1600.00) and 1002 (25001.71) differ; counts and control totals agree -> R02, R03 PASS; R04 +0.002329.
  BKSTM: 1001 closes at 1500.00 + 100.00 = 1600.00, master 1500.00; 1002 at 25001.71, master 25000.00 -> BR-S02 FAIL, RC 8.
  Restart (BR-O03): restore, post once -> after 27,651.71, all PASS, statements PASS.
20270201, BKPOST skipped (empty day): BKINT is refused (BR-O05), so WORK.HIST (DEP 100.00, INT 1.71), POSTCTL (1 posted) and
  INTCTL (remainder 0.002329) are those of 20270131. BKREC: before = after = 27,651.71, credits 101.71 -> R01 FAIL; valid 0 !=
  1 + 0 -> R02 FAIL; control dates 20270131 -> R03 FAIL; R04 +0.002329.
  R05: the day's interest of 1002 is missing (accrual, balance equal). R06: the DEP and the INT of 20270131 are extra. Restart: all PASS.
20270202, BKINT skipped (empty day): INTCTL dated 20270201 -> R03 FAIL; R05: accrual of 1002 missing. Restart: all PASS.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "statement"))
from rec_report import accounts_failed, movements_failed, report, signed  # noqa: E402
from cases import amt, card, CUSTOMER, NAMES  # noqa: E402


def bkval_refused(day):
    return f"BKVAL REFUSED: INVALID BUSINESS DATE\nDATE {day} LAST COMPLETED 00000000 IN PROGRESS\n"


def bkval_empty(day):
    counts = [("RECORDS READ", 0), ("VALID", 0), ("REJECTED", 0)]
    return "\n".join([f"BKVAL VALIDATION  BUSINESS DATE {day}", *(l.ljust(20) + f"{v:>9}" for l, v in counts),
                      "VALID AMOUNT".ljust(20) + signed("0", 2, 20)]) + "\n"


def statements(masters):
    moves = {"1001": ("1500.00", [("20270131", 1, "DEP", "S00000000001", "DEPOSIT", "100.00", "1600.00")]),
             "1002": ("25000.00", [("20270131", 999999, "INT", "INTEREST", "CREDIT INTEREST", "1.71", "25001.71")]),
             "2001": ("50.00", []), "3001": ("1000.00", [])}
    lines, s02 = ["BKSTM STATEMENTS  PERIOD 202701"], "PASS"
    for acct, (closing, moved) in moves.items():
        cust = CUSTOMER[acct]
        lines.append(f"STATEMENT ACCOUNT {acct:0>10} CUSTOMER {cust}")
        lines += [("    " + t).rstrip() for t in NAMES[cust]]
        lines.append("OPENING BALANCE".ljust(74) + amt(closing, 10))
        for day, seq, typ, tid, text, amount, running in moved:
            lines.append(f"{day} {seq:06d} {typ} {tid:<12} {text:<24} {amt(amount, 9)} {amt(running, 10)}")
            closing = running
        lines.append("CLOSING BALANCE".ljust(74) + amt(closing, 10))
        if masters.get(acct, closing) != closing:
            s02 = "FAIL"
            lines.append("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  " + amt(masters[acct], 10))
        lines.append("")
    return "\n".join(lines + ["STATEMENTS".ljust(20) + "4".rjust(9), "BR-S02 CLOSING = MASTER".ljust(30) + s02]) + "\n"


if __name__ == "__main__":
    (HERE / "empty.txt").write_text("")
    (HERE / "transactions_20270131.txt").write_text(card(1, "20270131", "DEP", "1001", "", 10000, "DEPOSIT") + "\n")
    for day in ("20290229", "21000229"):
        (HERE / f"expected_bkval_{day}.txt").write_text(bkval_refused(day))
    for day in ("20000229", "20280229"):
        (HERE / f"expected_bkval_{day}.txt").write_text(bkval_empty(day))
    files = {
        "bkrec_reloaded": report("20270131", "27550.00", "101.71", "0", "27550.00", "FAIL", "PASS", "PASS", "0.002329")
        + accounts_failed(2, "1001", "1600.00", "1500.00"),
        "bkstm_reloaded": statements({"1001": "1500.00", "1002": "25000.00"}),
        "bkrec_20270131": report("20270131", "27550.00", "101.71", "0", "27651.71", "PASS", "PASS", "PASS", "0.002329"),
        "bkstm_20270131": statements({}),
        "bkrec_no_post": report("20270201", "27651.71", "101.71", "0", "27651.71", "FAIL", "FAIL", "FAIL",
                                "0.002329") + accounts_failed(1, "1002", "25001.71", "25001.71")
        + movements_failed(2, "EXTRA", "1001", "S00000000001"),
        "bkrec_20270201": report("20270201", "27651.71", "0", "0", "27651.71", "PASS", "PASS", "PASS"),
        "bkrec_no_int": report("20270202", "27651.71", "0", "0", "27651.71", "PASS", "PASS", "FAIL")
        + accounts_failed(1, "1002", "25001.71", "25001.71"),
        "bkrec_20270202": report("20270202", "27651.71", "0", "0", "27651.71", "PASS", "PASS", "PASS"),
    }
    for name, text in files.items():
        (HERE / f"expected_{name}.txt").write_text(text)
