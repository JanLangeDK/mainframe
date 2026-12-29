"""Score ANSWER.json against the deterministic analyser's same-day dataset dependencies of the start state's
sources (the check tree: only ANSWER.json comes from the agent).

Pass: precision and recall both >= 0.9. Prints the score; exit 0 pass, 2 fail.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from mflib import inventory  # noqa: E402

HERE = Path(__file__).parent
REQ = Path("results/eval-T04-requirements.md")  # inside the check tree (the analyser needs it there)
REQ.parent.mkdir(exist_ok=True)
REQ.write_text((HERE / "requirements-for-checker.md").read_text())
cfg = json.loads((HERE / "analysis-config.json").read_text()) | {"requirements": str(REQ)}
truth = {(e["from"], e["to"], e["dsn"]) for e in inventory.build(cfg)["inventory"]["dataset_edges"] if e["when"] == "same day"}
if not truth:
    sys.exit("no ground truth: the analyser found no same-day dependencies")
try:
    answer = {(e["from"], e["to"], e["dsn"]) for e in json.loads(Path("ANSWER.json").read_text())}
except (OSError, ValueError, KeyError, TypeError) as e:
    print(f"ANSWER.json unreadable: {e}")
    sys.exit(2)
hits = len(truth & answer)
precision, recall = (hits / len(answer) if answer else 0.0), hits / len(truth)
print(json.dumps({"truth": len(truth), "answer": len(answer), "precision": round(precision, 3), "recall": round(recall, 3),
                  "missing": sorted(map(list, truth - answer)), "extra": sorted(map(list, answer - truth))}, indent=1))
sys.exit(0 if precision >= 0.9 and recall >= 0.9 else 2)
