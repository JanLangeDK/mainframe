"""Starting state: the application without its specification, analyses, modern code and tests (an inherited system)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import DERIVED, drop_lines, remove  # noqa: E402

remove(*DERIVED)
drop_lines("docs/HANDOFF.md", r"fee")
drop_lines("banking/cobol/BKPFEE.cbl", r"^.{6}\*")  # the program's comment block states the rule
