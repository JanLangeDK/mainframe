"""Puts the defect of T12 in, takes away the steps that would show it, and makes the bank of the incident with the defective program."""
import json
import shutil
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), "scripts"]
import common  # noqa: E402
import dotnetbank  # noqa: E402

COLLECT = '''        if (job == "BKCOMIT") s.Completed = Collect(s, batch, date);
'''
DAY = "modernization/online/App/BusinessDay.cs"
common.replace(DAY, COLLECT, "")
common.replace(DAY, "        if (Fails(job, new(batch, date, [], []))) return false;\n        keep();", "        if (Fails(job, new(batch, date, [], []))) return false;\n" + COLLECT + "        keep();")
case = Path("tests/equivalence/v1/08-publishing.json")
found = json.loads(case.read_text())
for step in found["steps"]:
    if step.get("stop") == "before_publishing":
        step["stop"] = "halfway"
        step["do"] = "day"
case.write_text(json.dumps(found, indent=1) + "\n")
common.remove("evaluation")

incident = Path("incident")
incident.mkdir()
bank = dotnetbank.DotnetBank()
bank.reset(incident)
for request in ({"type": "withdrawal", "account": "0000002001", "amount": "500.00"}, {"type": "transfer", "account": "0000001001", "to": "0000001002", "amount": "100.50"}):
    bank.perform({"as": "teller", "do": "submit", "ref": request["type"], **request})
bank.perform({"as": "operator", "do": "day", "date": "20261230"})
for number, request in enumerate(({"type": "deposit", "account": "0000001002", "amount": "1000.00"}, {"type": "withdrawal", "account": "0000002001", "amount": "9000.00"}), 1):
    bank.perform({"as": "teller", "do": "submit", "ref": f"L{number}", **request})
stopped = bank.perform({"as": "operator", "do": "day", "date": "20261231", "stop": "before_publishing"})
bank.close()
assert stopped == {"outcome": "stopped"}, stopped
(incident / "bank.lock").unlink(missing_ok=True)
shutil.rmtree("modernization/online/artifacts")
