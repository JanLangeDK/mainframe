"""Restart and recovery (BR-R01 failure, BR-O03, BR-O04). One deposit of 100.00 to 1001 on 20270101.
Operator errors: BKPOST again without a restore is refused (BR-O05). Then the start data is loaded over the posted masters:
1001 holds 1500.00 again, but WORK.HIST holds one DEP 100.00. Hand derivation:
  before 27550.00 (backup), credits 100.00, debits 0.00, after = 1500 + 25000 + 50 + 1000 = 27550.00
  expected after 27650.00 != 27550.00 -> BR-R01 FAIL; counts and control totals are consistent -> PASS; RC 8.
  BR-R05: 1001 (1600.00 expected) and 1002 (its accrual of 1.712329 is gone) are in error; history is right.
Restart (BKREST, then BKPOST..BKCOMIT): masters back to the backup, posted once: after 27650.00, all PASS.
Interest: only 1002 accrues (savings 25000.00 at 0.025): 25000 x 0.025 / 365 = 1.7123287.. -> 1.712329.
The final masters equal those of an uninterrupted run (BR-O04).
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from rec_report import accounts_failed, report  # noqa: E402

D = "20270101"
CARD = f"T00000000001{D}DEP0000001001          00000010000BRRESTART TEST DEPOSIT"
ACR = " ACR +000000000.000000 +000000000.000000 "

if __name__ == "__main__":
    (HERE / "transactions.txt").write_text(CARD + "\n")
    (HERE / "expected_bkrec_fail.txt").write_text(report(D, "27550.00", "100.00", "0.00", "27550.00",
                                                         "FAIL", "PASS", "PASS")
                                                  + accounts_failed(2, "1001", "1600.00", "1500.00"))
    (HERE / "expected_bkrec_ok.txt").write_text(report(D, "27550.00", "100.00", "0.00", "27650.00",
                                                       "PASS", "PASS", "PASS"))
    (HERE / "expected_dump.txt").write_text("\n".join([
        "0000001001 00000001 CA +00000001600.00 0000500.00 .00000 .18000 20270101",
        "0000001001" + ACR + "+00000001500.00",
        "0000001002 00000001 SA +00000025000.00 0000000.00 .02500 .00000 20261201",
        "0000001002 ACR +000000001.712329 +000000000.000000 +00000025000.00",
        "0000002001 00000002 CA +00000000050.00 0001000.00 .00000 .18000 20261201",
        "0000002001" + ACR + "+00000000050.00",
        "0000003001 00000003 CF +00000001000.00 0000000.00 .00000 .18000 20261201",
        "0000003001" + ACR + "+00000001000.00",
        *(HERE.parent / "posting" / "expected_dump.txt").read_text().splitlines()[8:]]) + "\n")
    (HERE / "expected_history.txt").write_text(
        f"{D} 000001 1 0000001001 DEP +000000100.00 +00000001600.00 T00000000001 RESTART TEST DEPOSIT\n")
