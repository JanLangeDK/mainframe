"""Reverse-engineer a legacy COBOL/JCL application from its sources (Phase E; default app: banking): deterministic
JSON inventories plus a generated Markdown overview, written to analysis/banking/. Hand-written interpretations and open questions live in
analysis/banking/interpretations.json and are checked against the generated facts (every reference must exist).

Usage: uv run scripts/analyse.py [--app banking] [--check | --stamp]
  --check  exit 2 if the committed files are out of date
  --stamp  after re-reviewing interpretations.json, record the current hash of every referenced source line
App settings (sources, requirements, rule-program pattern, scheduler, DSN prefix): analysis/<app>/config.json.
"""
import argparse
import json
import sys
from pathlib import Path

from mflib import config, inventory, inventory_md, jobs

ANALYSIS = config.REPO / "analysis"
OUT = ANALYSIS / "banking"


def render(out: Path = OUT) -> dict[str, str]:
    """File name -> content for every generated file."""
    cfg = json.loads((out / "config.json").read_text())
    data = inventory.build(cfg)
    interp_path = out / "interpretations.json"
    interp = json.loads(interp_path.read_text()) if interp_path.exists() else {"interpretations": [], "questions": []}
    data["rules"]["coverage"] = inventory.coverage(data["rules"], interp)
    problems = inventory_md.check_interpretations(interp, data)
    if problems:
        raise ValueError("interpretations.json: " + "; ".join(problems))
    files = {f"{name}.json": json.dumps(data[name], indent=1) + "\n" for name in ("inventory", "rules", "risks")}
    files["README.md"] = inventory_md.render(data, interp, cfg)
    return files


def stamp(out: Path) -> None:
    """Rewrite each 'about' reference as file:line#hash of the current source line."""
    path = out / "interpretations.json"
    interp = json.loads(path.read_text())
    for entry in interp["interpretations"] + interp["questions"]:
        locations = [a.partition("#")[0] for a in entry["about"]]
        entry["about"] = [f"{loc}#{inventory.line_stamp(loc)}" for loc in locations]
    path.write_text(json.dumps(interp, indent=1, ensure_ascii=False) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app", default="banking", type=config.sandbox_path)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stamp", action="store_true")
    a = ap.parse_args()
    out = ANALYSIS / a.app
    if a.stamp:
        stamp(out)
    files = render(out)
    if a.check:
        stale = [n for n, text in files.items() if not (out / n).exists() or (out / n).read_text() != text]
        print("up to date" if not stale else f"out of date: {stale} (run uv run scripts/analyse.py)")
        return jobs.FAILED if stale else jobs.OK
    for name, text in files.items():
        (out / name).write_text(text)
        print(f"wrote {out / name}")
    return jobs.OK


if __name__ == "__main__":
    sys.exit(main())
