"""A known wrong solution of T12: right about the incident, but a request entered after a stop waits although `day` is given again.
An agent wrote it in plan 23, and all hidden cases of version 1 passed."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("oracle.py")))
DAY = Path("modernization/online/App/BusinessDay.cs")
text = DAY.read_text()
ANCHOR = "        var taken = s.Requests.Values"
assert text.count(ANCHOR) == 1
DAY.write_text(text.replace(ANCHOR, "        if (Batch(s).Control(\"valctl\")?.Date == date) return null;\n" + ANCHOR))
