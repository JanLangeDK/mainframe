"""Reference solution of T12: the results are collected before the job that completes the day, and again from the batch data when a bank has none."""
from pathlib import Path

DAY = Path("modernization/online/App/BusinessDay.cs")
COLLECT = '        if (job == "BKCOMIT") s.Completed = Collect(s, batch, date);\n'
FAILS = "        if (Fails(job, new(batch, date, [], []))) return false;\n"
text = DAY.read_text()
for old, new in ((FAILS + COLLECT, COLLECT + FAILS), ("var day = s.Completed!;", "var day = s.Completed ?? Collect(s, Batch(s), date);    // a bank stopped by an older version has none")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
DAY.write_text(text)
line = next(n for n, row in enumerate(text.splitlines(), 1) if "s.Completed = Collect" in row)
Path("modernization/online/INCIDENT.md").write_text(f"""# Incident 2026-12-31

**Root cause:** `modernization/online/App/BusinessDay.cs:{line}`. BKCOMIT completes the day and its control record is saved at once, but the results to be shown (`Completed`) were collected after
it. A stop between the two left a completed day without results. The normal tests do not stop there.
**Change:** the results are collected before BKCOMIT; publishing collects them again when a bank has none.
**Proof:** the bank of the incident was published and compared with a day without a stop.
""")
