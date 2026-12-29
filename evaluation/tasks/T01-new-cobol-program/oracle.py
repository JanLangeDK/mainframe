"""Reference program (validates the checks, not an agent)."""
from pathlib import Path

Path("cobol/ACCTSUM.cbl").write_text((Path(__file__).parent / "ACCTSUM.reference.cbl").read_text())
