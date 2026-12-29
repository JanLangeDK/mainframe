"""Reference solution (validates the checks, not an agent): the implementation's BKSTM as at the base commit.
EVAL_REPO and EVAL_BASE are given to scripted controls only."""
import os
import subprocess
from pathlib import Path

path = "modernization/banking/python/semantic/jobs.py"
show = ["git", "-C", os.environ["EVAL_REPO"], "show", f"{os.environ['EVAL_BASE']}:{path}"]
Path(path).write_text(subprocess.run(show, capture_output=True, text=True, check=True).stdout)
