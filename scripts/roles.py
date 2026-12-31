"""Gives each role in a blind modernization only its own files (improvement plan 28; evaluation/blind/roles/README.md).

Usage: uv run scripts/roles.py make ROLE FOLDER     a new folder with exactly the files of the role, and a list of their checksums
       uv run scripts/roles.py check ROLE FOLDER    nothing too much, missing, changed or linked
       uv run scripts/roles.py probe ROLE           every attempt of the box of plan 24 to get out, started from the folder of the role. No model
Roles: evaluation/blind/roles/roles.json
Exit: 0 ok | 2 a wrong folder or an open way | 5 refused
"""
import argparse
import json
import sys
from pathlib import Path

import blind
from mflib import blindprobe, config, jobs, legacyexport, roles


def source() -> dict[str, bytes]:
    files, _, _ = legacyexport.build(blind.manifest()["source_commit"])
    return {name: text.encode() for name, text in files.items()}


def probe(role: str) -> int:
    with blind.workplace() as place:
        folder = Path(place) / "source"
        roles.make(role, folder, source())
        rows = blindprobe.run(Path(place), folder)
    for row in rows:
        if not row["held"]:
            print(f"OPEN {row['wall']} {row['name']}: {row['why']}")
    held = sum(r["held"] for r in rows)
    print(f"{role}: {held}/{len(rows)} as they must be")
    return jobs.OK if held == len(rows) else jobs.FAILED


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["make", "check", "probe"])
    ap.add_argument("role", choices=sorted(roles.manifest()["roles"]))
    ap.add_argument("folder", nargs="?", type=Path)
    a = ap.parse_args()
    if a.action == "probe":
        return probe(a.role)
    if a.folder is None or config.REPO in a.folder.resolve().parents or (a.action == "make") == a.folder.exists():
        print("refused: name a folder outside the repository, a new one for make", file=sys.stderr)
        return jobs.USAGE
    contract = roles.HOME / roles.manifest()["slice"] / "contract.json"
    if a.role != "specification" and (waits := roles.undecided(json.loads(contract.read_text()))):
        print("refused: " + "; ".join(waits), file=sys.stderr)
        return jobs.USAGE
    if a.action == "make":
        print(*roles.make(a.role, a.folder, source())["sha256"], sep="\n")
        return jobs.OK
    found = roles.problems(a.role, a.folder, source())
    print("\n".join(found) or "ok  exactly the files of the role")
    return jobs.FAILED if found else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
