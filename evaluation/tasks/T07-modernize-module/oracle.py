"""Reference solution (validates the checks, not an agent): the implementation's BKSTM as at the base commit."""
import subprocess
from pathlib import Path

path = "modernization/banking/python/semantic/jobs.py"
Path(path).write_text(subprocess.run(["git", "show", f"HEAD~1:{path}"], capture_output=True, text=True, check=True).stdout)
