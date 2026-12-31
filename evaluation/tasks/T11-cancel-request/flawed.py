"""A plausible wrong solution of T11: cancelling works, but the day of cancelling is not kept, so archiving treats the request unlike the others (CR-6)."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("oracle.py")))
REQUESTS = Path("modernization/online/App/Requests.cs")
text = REQUESTS.read_text()
RIGHT = "Status = RequestStatus.Cancelled, CancelledOn = s.ShownDay() }"
assert text.count(RIGHT) == 1
REQUESTS.write_text(text.replace(RIGHT, "Status = RequestStatus.Cancelled }"))
