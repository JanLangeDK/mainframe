"""Starting state: BKPFEE has lost its once-per-day guard (a defect), the program's comments removed with it.
task.json then builds BKPFEE and BKPOST, so MVS shows the defect until the agent rebuilds them."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import drop_lines, replace  # noqa: E402

SRC = "banking/cobol/BKPFEE.cbl"
replace(SRC, "               AND AC-BALANCE < ZERO AND AC-FEE-DATE NOT = LK-BUS-DATE\n",
        "               AND AC-BALANCE < ZERO\n")
drop_lines(SRC, r"^.{6}\*")
