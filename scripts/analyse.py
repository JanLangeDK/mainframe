"""Reverse-engineer the banking application from its sources (Phase E): deterministic JSON inventories plus a
generated Markdown overview, written to analysis/banking/. Hand-written interpretations and open questions live in
analysis/banking/interpretations.json and are checked against the generated facts (every reference must exist).

Usage: uv run scripts/analyse.py [--check]     (--check: exit 2 if the committed files are out of date)
"""
import argparse
import json
import sys

from mflib import config, inventory, inventory_md, jobs

APP = config.REPO / "banking"
REQUIREMENTS = config.REPO / "docs" / "banking" / "REQUIREMENTS.md"
OUT = config.REPO / "analysis" / "banking"


def render() -> dict[str, str]:
    """File name -> content for every generated file."""
    data = inventory.build(APP, REQUIREMENTS)
    interp_path = OUT / "interpretations.json"
    interp = json.loads(interp_path.read_text()) if interp_path.exists() else {"interpretations": [], "questions": []}
    problems = inventory_md.check_interpretations(interp, data)
    if problems:
        raise ValueError("interpretations.json: " + "; ".join(problems))
    files = {f"{name}.json": json.dumps(data[name], indent=1) + "\n" for name in ("inventory", "rules", "risks")}
    files["README.md"] = inventory_md.render(data, interp)
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = render()
    if a.check:
        stale = [n for n, text in files.items() if not (OUT / n).exists() or (OUT / n).read_text() != text]
        print("up to date" if not stale else f"out of date: {stale} (run uv run scripts/analyse.py)")
        return jobs.FAILED if stale else jobs.OK
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text)
        print(f"wrote {OUT / name}")
    return jobs.OK


if __name__ == "__main__":
    sys.exit(main())
