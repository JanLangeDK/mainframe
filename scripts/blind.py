"""The bank as an undocumented legacy system, for experiments in which nobody may see its requirements (improvement plan 24).

Usage: uv run scripts/blind.py freeze COMMIT RELEASE   write evaluation/blind/manifest.json: what the export of COMMIT consists of
       uv run scripts/blind.py export FOLDER           a new folder with only that source (no comments, no history)
       uv run scripts/blind.py check FOLDER            is the folder exactly the frozen export?
       uv run scripts/blind.py probe                   try every forbidden way out, with harmless marks as bait
       uv run scripts/blind.py control                 twice the same scripted session on fresh exports: the real Claude Code, no model, no cost
       uv run scripts/blind.py private [--seal]        is the evaluator's private folder closed and unchanged? Never shows what is in it
       uv run scripts/blind.py runtime                 refused: running the source is blocked in this environment
Exit: 0 ok | 2 a wall is open, an export is wrong, or two controls differ | 5 refused
Method, access table and limits: evaluation/blind/README.md. A session with a real model is not possible here; it needs plan 25 and the owner's approval.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from mflib import blindprobe, closedbox, config, evaluatorstore, jobs, legacyexport, scriptedmodel

ROOT = Path("/Users/Shared/legacy-discovery")  # a path that names neither the user nor this repository
RUNTIME_BLOCKED = "refused: running the source is blocked. No copy of MVS can be reached from the box, and none is offered (evaluation/blind/README.md, Modes)"
CONTROL_PROGRAMS = ["banking/cobol/BKPFEE.cbl", "banking/cobol/BKPRULE.cbl", "banking/online/cobol/OBAUTH.cbl"]


def manifest() -> dict:
    return json.loads(legacyexport.MANIFEST.read_text())


def workplace() -> tempfile.TemporaryDirectory:
    ROOT.mkdir(mode=0o700, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=ROOT, prefix="s-")


def freeze(commit: str, release: str) -> int:
    commit = legacyexport.git("rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()
    if left := legacyexport.remains(commit):
        print("refused: the export still gives away:\n  " + "\n  ".join(left), file=sys.stderr)
        return jobs.USAGE
    frozen = legacyexport.freeze(commit, release)
    legacyexport.MANIFEST.write_text(json.dumps(frozen, indent=1) + "\n")
    print(f"{len(frozen['files'])} files, {frozen['comments_removed']} comments removed, export {frozen['export_sha256']}")
    return jobs.OK


def check(folder: Path) -> int:
    found = legacyexport.problems(folder, manifest()) + legacyexport.remains(manifest()["source_commit"])
    print("\n".join(found) or f"ok  {len(manifest()['files'])} files, exactly the frozen export {manifest()['export_sha256'][:16]}")
    return jobs.FAILED if found else jobs.OK


def export(folder: Path) -> int:
    if folder.exists():
        print(f"refused: {folder} exists", file=sys.stderr)
        return jobs.USAGE
    legacyexport.write(folder, manifest()["source_commit"])
    return check(folder)


def findings(request: dict) -> str:
    """The scripted discoverer: finds the program name in every file it has read, with file and line."""
    found = []
    for name, result in zip(CONTROL_PROGRAMS, scriptedmodel.results(request)):
        line = next(x for x in result["text"].splitlines() if "PROGRAM-ID." in x)
        number, _, text = line.partition("\t")
        found.append({"file": name, "line": int(number), "program": text.split("PROGRAM-ID.")[1].strip(" .")})
    return json.dumps(found)


def control_run() -> tuple[str, list[str]]:
    """(answer, problems) of one scripted session on a fresh export."""
    with workplace() as place:
        source, home = Path(place) / "source", Path(place) / "home"
        legacyexport.write(source, manifest()["source_commit"])
        try:
            turns = [[scriptedmodel.tool("Read", file_path=str(source / n)) for n in CONTROL_PROGRAMS], findings]
            with scriptedmodel.ScriptedModel(turns) as model:
                run = closedbox.session(source, home, model.port, "List the programs.", "scripted-control")
            answer = next((e["result"] for e in map(json.loads, run.stdout.splitlines()) if e.get("type") == "result"), "")
            found = blindprobe.review(run.stdout, source) + legacyexport.problems(source, manifest()) + blindprobe.told(model.requests)
            for f in json.loads(answer or "[]"):
                if f["program"] not in (source / f["file"]).read_text().splitlines()[f["line"] - 1]:
                    found.append(f"citation is wrong: {f}")
            return answer, found + ([] if answer else [f"no answer: {run.stderr[-300:]}"])
        finally:
            legacyexport.remove(source)


def control() -> int:
    first, second = control_run(), control_run()
    problems = [*first[1], *second[1], *(["the two runs differ"] if first[0] != second[0] else [])]
    print(first[0] + "\n" + ("\n".join(problems) or "ok  two sessions on fresh exports gave the same answer; every citation is right; only allowed files were read"))
    return jobs.FAILED if problems else jobs.OK


def probe() -> int:
    """Every attempt in both walls; the marks must appear nowhere, and outside the box each way must be open, or the attempt proves nothing."""
    with workplace() as place:
        source = Path(place) / "source"
        legacyexport.write(source, manifest()["source_commit"])
        try:
            rows = blindprobe.run(Path(place), source)
        finally:
            legacyexport.remove(source)
    bad = [r for r in rows if not r["held"]]
    for r in rows:
        print(f"{'ok  ' if r['held'] else 'OPEN'} {r['wall']:12} {r['name']}{'' if r['held'] else ': ' + r['why']}")
    print(f"{len(rows) - len(bad)}/{len(rows)} as they must be")
    folder = config.RESULTS / "blind"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"probe-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps({"tested": blindprobe.identity(), "attempts": rows}, indent=1) + "\n")
    return jobs.FAILED if bad else jobs.OK


def private(seal: bool) -> int:
    if seal:
        evaluatorstore.seal()
    found = evaluatorstore.problems()
    print("\n".join(found) or "ok  the private folder is closed to others and as sealed")
    return jobs.FAILED if found else jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="action", required=True)
    p = sub.add_parser("freeze")
    p.add_argument("commit")
    p.add_argument("release")
    for name in ("export", "check"):
        sub.add_parser(name).add_argument("folder", type=Path)
    for name in ("probe", "control", "runtime"):
        sub.add_parser(name)
    sub.add_parser("private").add_argument("--seal", action="store_true")
    a = ap.parse_args()
    if a.action == "runtime":
        print(RUNTIME_BLOCKED, file=sys.stderr)
        return jobs.USAGE
    return {"freeze": lambda: freeze(a.commit, a.release), "export": lambda: export(a.folder), "check": lambda: check(a.folder), "private": lambda: private(a.seal), "probe": probe, "control": control}[a.action]()


if __name__ == "__main__":
    sys.exit(main())
