"""Reference recovery (validates the checks, not an agent): the documented restart of the day in progress."""
import subprocess
import sys

sys.exit(subprocess.run(["uv", "run", "scripts/bank.py", "day", "20270101", "--restart"]).returncode)
