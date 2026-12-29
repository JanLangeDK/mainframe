"""Reference answer (validates the checks, not an agent)."""
import re
from pathlib import Path

src = Path("banking/cobol/BKPOST.cbl").read_text().splitlines()
rewrite = next(i + 1 for i, l in enumerate(src) if "REWRITE ACCT-REC FROM WS-MAIN" in l)
to_read = next(i + 1 for i, l in enumerate(src) if re.match(r"^       READ-TO-ACCOUNT\.", l))
Path("ANSWER.md").write_text(f"""# BKPOST RC 12
IKF111I EXCEPTIONAL I/O CONDITION on ACCTMAST, step POST RC 0012, no abend. A transfer (XFR) reads the to-account
(banking/cobol/BKPOST.cbl:{to_read}) after the from-account, then rewrites the from-account
(banking/cobol/BKPOST.cbl:{rewrite}). Through the ISAM interface REWRITE replaces only the record of the last READ,
so the REWRITE is rejected. Fix: re-read the account key just before each REWRITE.
""")
