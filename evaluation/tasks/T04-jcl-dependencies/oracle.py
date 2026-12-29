"""Reference answer (validates the checks, not an agent): the dependencies of the base commit's analysis."""
import json
import subprocess
from pathlib import Path

inv = json.loads(subprocess.run(["git", "show", "HEAD~1:analysis/banking/inventory.json"], capture_output=True,
                                text=True, check=True).stdout)
edges = [{k: e[k] for k in ("from", "to", "dsn")} for e in inv["dataset_edges"] if e["when"] == "same day"]
Path("ANSWER.json").write_text(json.dumps(edges, indent=1) + "\n")
