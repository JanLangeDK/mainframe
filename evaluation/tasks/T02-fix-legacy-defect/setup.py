"""Starting state: BKPFEE has lost its once-per-day guard (a defect), the program's comments removed with it.
The defect is only in the sandbox source; the check rebuilds BKPFEE and BKPOST on MVS from the check tree."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import drop_lines, replace  # noqa: E402

SRC = "banking/cobol/BKPFEE.cbl"
replace(SRC, "               AND AC-BALANCE < ZERO AND AC-FEE-DATE NOT = LK-BUS-DATE\n",
        "               AND AC-BALANCE < ZERO\n")
drop_lines(SRC, r"^.{6}\*")
