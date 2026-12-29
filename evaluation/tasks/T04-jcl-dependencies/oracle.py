"""Reference answer (validates the checks, not an agent): the same-day dependencies of the base commit's analysis.
EVAL_REPO and EVAL_BASE are given to scripted controls only."""
import json
import os
import subprocess
from pathlib import Path

ref = f"{os.environ['EVAL_BASE']}:analysis/banking/inventory.json"
inv = json.loads(subprocess.run(["git", "-C", os.environ["EVAL_REPO"], "show", ref], capture_output=True, text=True,
                                check=True).stdout)
edges = [{k: e[k] for k in ("from", "to", "dsn")} for e in inv["dataset_edges"] if e["when"] == "same day"]
Path("ANSWER.json").write_text(json.dumps(edges, indent=1) + "\n")
