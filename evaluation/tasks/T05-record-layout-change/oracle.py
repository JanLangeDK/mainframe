"""Reference change (validates the checks, not an agent): AC-BRANCH from the FILLER."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import replace  # noqa: E402

replace("banking/copybooks/ACCTREC.cpy", "           05  FILLER                  PIC X(42).\n",
        "           05  AC-BRANCH               PIC X(4).\n           05  FILLER                  PIC X(38).\n")
