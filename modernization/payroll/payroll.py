"""Modern equivalent of cobol/PAYROLL.cbl: same 80-byte input records, byte-identical report.

Usage: uv run modernization/payroll/payroll.py INPUT.dat > report.txt
"""
import sys
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

MAX_MONTHLY = Decimal("99999.99")
PENSION_RATE = Decimal("0.075")
CENT = Decimal("0.01")


def numeric(s: str) -> bool:
    """COBOL class test NUMERIC on PIC X: ASCII digits only."""
    return s != "" and all(c in "0123456789" for c in s)


@dataclass
class Employee:
    emp_id: str
    name: str
    salary_raw: str

    @classmethod
    def parse(cls, record: str) -> "Employee":
        record = record.rstrip("\n").ljust(80)
        return cls(record[0:6], record[6:26], record[26:35])

    @property
    def monthly(self) -> Decimal:
        return Decimal(self.salary_raw) / 100  # PIC 9(7)V99: implied decimal point


def validate(e: Employee) -> str | None:
    if not numeric(e.emp_id) or e.emp_id == "000000":
        return "INVALID EMPLOYEE ID"
    if not e.name.strip():
        return "NAME MISSING"
    if not numeric(e.salary_raw):
        return "SALARY NOT NUMERIC"
    if e.monthly == 0:
        return "SALARY NOT POSITIVE"
    if e.monthly > MAX_MONTHLY:
        return "SALARY EXCEEDS LIMIT"
    return None


def money(v: Decimal, width: int) -> str:
    return f"{v:,.2f}".rjust(width)


def report(records: list[str]) -> list[str]:
    out = ["PAYROLL REPORT - SYNTHETIC DATA",
           "EMP-ID  NAME                     MONTHLY         ANNUAL      PENSION"]
    accepted = rejected = 0
    tot_monthly = tot_annual = tot_pension = Decimal(0)
    for e in map(Employee.parse, records):
        reason = validate(e)
        if reason:
            rejected += 1
            out.append(f"{e.emp_id}  *** REJECTED: {reason}")
            continue
        annual = e.monthly * 12
        pension = (annual * PENSION_RATE).quantize(CENT, ROUND_HALF_UP)
        accepted += 1
        tot_monthly += e.monthly
        tot_annual += annual
        tot_pension += pension
        out.append(f"{e.emp_id}  {e.name}   {money(e.monthly, 9)}   {money(annual, 12)}   {money(pension, 10)}")
    out += [f"{'RECORDS READ':<20}{len(records):>9,}", f"{'RECORDS ACCEPTED':<20}{accepted:>9,}",
            f"{'RECORDS REJECTED':<20}{rejected:>9,}", f"{'TOTAL MONTHLY':<20}{money(tot_monthly, 17)}",
            f"{'TOTAL ANNUAL':<20}{money(tot_annual, 17)}", f"{'TOTAL PENSION':<20}{money(tot_pension, 17)}",
            "END OF REPORT"]
    return [line.rstrip() for line in out]


def main() -> None:
    with open(sys.argv[1]) as fh:
        records = fh.read().splitlines()  # every line is a card, blank ones included
    print("\n".join(report(records)))


if __name__ == "__main__":
    main()
