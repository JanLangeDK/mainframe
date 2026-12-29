"""Reference solution (validates the checks, not an agent): restore half-up rounding (R2)."""
from pathlib import Path

RULES = Path("modernization/banking/python/semantic/rules.py")
s = RULES.read_text().replace("ROUND_HALF_EVEN, ROUND_HALF_UP,", "ROUND_HALF_UP,", 1)
RULES.write_text(s.replace('quantize(Decimal("0.01"), ROUND_HALF_EVEN)', 'quantize(Decimal("0.01"), ROUND_HALF_UP)'))
