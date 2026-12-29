"""Starting state: BKPOST without the re-read before REWRITE (the defect of MVS job 224), its documented explanation
removed, and the job listing of the failed run in incident/."""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from common import DERIVED, drop_lines, remove, replace  # noqa: E402

SRC = "banking/cobol/BKPOST.cbl"
for key in ("WS-MAIN", "WS-TO"):
    replace(SRC, f"           MOVE AC-NO OF {key} TO WS-KEY.\n           PERFORM REREAD-FOR-UPDATE.\n", "")
drop_lines(SRC, r"^       REREAD-FOR-UPDATE\.", following=3)
remove(*DERIVED)
remove("scripts/analyse.py", "scripts/mflib/inventory.py", "scripts/mflib/inventory_md.py",
       "tests/unit/test_analysis.py")  # the analyser states the rule, and cannot run without analysis/
drop_lines(".claude/rules/cobol-68.md", r"REWRITE \(ISAM interface\)", following=1)
drop_lines("docs/CAPABILITIES.md", r"REWRITE after reading a different key")
drop_lines("docs/JOURNAL.md", r"IKF111I")
drop_lines("docs/HANDOFF.md", r"REWRITE")
shutil.copytree(Path(__file__).parent / "incident", "incident")
