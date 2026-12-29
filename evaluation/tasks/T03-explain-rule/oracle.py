"""Reference answer (validates the checks, not an agent)."""
from pathlib import Path

src = Path("banking/cobol/BKPFEE.cbl").read_text().splitlines()
line = next(i + 1 for i, l in enumerate(src) if "IF AC-TYPE = 'C'" in l)
Path("ANSWER.md").write_text(f"""# Overdraft fee
BKPFEE (banking/cobol/BKPFEE.cbl:{line}) charges 25.00 when a debit takes a current account (AC-TYPE = 'C') from a
balance that is not less than zero to a negative balance, and AC-FEE-DATE is not today's business date. BKPOST
then sets AC-FEE-DATE to the business date, so the fee is charged at most once per business day; on the next
day a new crossing is charged again.
""")
