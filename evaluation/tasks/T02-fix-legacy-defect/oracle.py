"""Reference fix (validates the checks, not an agent): restore the once-per-day guard (BR-P05)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import replace  # noqa: E402

replace("banking/cobol/BKPFEE.cbl", "               AND AC-BALANCE < ZERO\n",
        "               AND AC-BALANCE < ZERO AND AC-FEE-DATE NOT = LK-BUS-DATE\n")
