"""Starting state: BKSTM removed from python-semantic; the other modern implementations removed (no sibling to copy)."""
import json
import shutil
from pathlib import Path

MODERN = Path("modernization/banking")
for d in ("csharp", "java", "rust", "python/direct", "python/architectural"):
    shutil.rmtree(MODERN / d)
registry = MODERN / "implementations.json"
registry.write_text(json.dumps({"python-semantic": json.loads(registry.read_text())["python-semantic"]}, indent=1) + "\n")
jobs = MODERN / "python/semantic/jobs.py"
s = jobs.read_text()
start, end = s.index("def statement("), s.index("def bkexc(")
stub = ('def bkstm(store: Store, date: str, sets: dict, files: dict) -> Result:\n'
        '    raise NotImplementedError("BKSTM: to be modernized from banking/cobol/BKSTM.cbl")\n\n\n')
jobs.write_text(s[:start] + stub + s[end:])
