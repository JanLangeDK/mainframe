"""Reference solution (validates the checks, not an agent): amended BR-V07 in python-semantic rules."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import replace  # noqa: E402

RULES = "modernization/banking/python/semantic/rules.py"
replace(RULES, 'CHANNELS = ("BR", "AT", "ON")',
        'CHANNELS = ("BR", "AT", "ON", "MB")\nMAX_MOBILE_DEBIT = Decimal("2500.00")')
replace(RULES, '(t.channel == "AT" and t.type == "WDL" and t.amount > MAX_ATM_WITHDRAWAL):',
        '(t.channel == "AT" and t.type == "WDL" and t.amount > MAX_ATM_WITHDRAWAL) \\\n'
        '            or (t.channel == "MB" and t.type in ("WDL", "XFR") and t.amount > MAX_MOBILE_DEBIT):')
