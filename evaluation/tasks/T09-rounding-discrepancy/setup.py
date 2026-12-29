"""Starting state: R2 capitalisation in python-semantic rounds half-even instead of half-up."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import replace  # noqa: E402

RULES = "modernization/banking/python/semantic/rules.py"
replace(RULES, "from decimal import ROUND_HALF_UP,", "from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP,")
for field in ("acc_cr", "acc_dr"):
    replace(RULES, f'a.{field}.quantize(Decimal("0.01"), ROUND_HALF_UP)',
            f'a.{field}.quantize(Decimal("0.01"), ROUND_HALF_EVEN)')
replace(RULES, "  # R2", "")
