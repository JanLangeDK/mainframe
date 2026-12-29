"""ACCTREC must keep 120 bytes and every existing field's offset, with AC-BRANCH PIC X(4) at offset 78 (from FILLER)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from mflib import cobolscan  # noqa: E402

BEFORE = {"AC-FLAG": 0, "AC-NO": 1, "AC-CUST-ID": 11, "AC-TYPE": 19, "AC-STATUS": 20, "AC-BALANCE": 21,
          "AC-OD-LIMIT": 28, "AC-CR-RATE": 33, "AC-OD-RATE": 36, "AC-ACC-CR": 39, "AC-ACC-DR": 47,
          "AC-STMT-OPEN": 55, "AC-LAST-ACT": 62, "AC-FEE-DATE": 70}
(root,) = cobolscan.scan_copybook(Path("banking/copybooks/ACCTREC.cpy"))
rows = {r["name"]: r for r in cobolscan.layout_rows(root)}
problems = [f"record size {root.size}, expected 120"] if root.size != 120 else []
problems += [f"{n} at offset {rows[n]['offset'] if n in rows else 'missing'}, expected {o}"
             for n, o in BEFORE.items() if n not in rows or rows[n]["offset"] != o]
b = rows.get("AC-BRANCH")
if not b or (b["offset"], b["size"], b["pic"]) != (78, 4, "X(4)"):
    problems.append(f"AC-BRANCH {b and (b['offset'], b['size'], b['pic'])}, expected offset 78 PIC X(4)")
print("\n".join(problems) or "layout as required")
sys.exit(2 if problems else 0)
