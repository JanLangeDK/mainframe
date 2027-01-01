"""One blind discovery session on the undocumented export, in the closed box (improvement plan 25).

Usage: uv run scripts/discover.py control      the whole way with the scripted stand-in: box, relay, answer, checks. No model, no cost
       uv run scripts/discover.py run          the approved paid session (evaluation/blind/discovery/config.json); refused when its number of runs is used up
       uv run scripts/discover.py check RUN    checks a stored answer again
       uv run scripts/discover.py record RUN   copies the record of a run for a reviewer: no source, no answer, no checksum of the export
Raw requests and answers stay in ~/mainframe/evaluator-private/runs/<time>/. Only counts are printed: the answer may hold the private rule.
"Valid" is about form, citations, isolation and limits. It does not say that a rule is right.
Exit: 0 valid answer | 2 invalid answer, leak, limit or failure (recorded as such) | 5 refused
"""
import argparse
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import blind
from mflib import blindprobe, closedbox, config, evaluatorstore, findings, jobs, legacyexport, relay, scriptedmodel

HERE = config.REPO / "evaluation" / "blind" / "discovery"
RUNS = evaluatorstore.PRIVATE / "runs"
CONTROL = [("banking/cobol/BKCTL.cbl", 40, 50), ("banking/cobol/BKPRULE.cbl", 20, 30)]


def settings() -> dict:
    return json.loads((HERE / "config.json").read_text())


def prompt() -> str:
    text, scope = (HERE / "prompt.md").read_text(), settings()["scope"]
    return text.replace("{rules}", scope["rules"]).replace("{boundary}", scope["boundary"])


def holdout() -> legacyexport.Holdout:
    """What the private variation replaces is said in the private folder only."""
    folder = evaluatorstore.PRIVATE / "holdout-1"
    return tuple((name, (folder / file).read_text()) for name, file in json.loads((folder / "files.json").read_text()).items())


def identity(sealed: dict) -> dict:
    """What the run stood on, all of it fixed before the start."""
    files = [HERE / "config.json", HERE / "prompt.md", evaluatorstore.SEAL, *(Path(m.__file__) for m in (closedbox, relay, legacyexport, findings))]
    return {"commit": legacyexport.git("rev-parse", "HEAD").decode().strip(), "export_sha256": sealed["export_sha256"], "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}, "claude": blindprobe.identity()["claude"], "macos": blindprobe.identity()["macos"]}


def session(folder: Path, exported: legacyexport.Holdout, key: str, upstream) -> dict:
    """The session and everything known about it. `folder` is private and keeps the raw record."""
    wanted, base = settings(), blind.manifest()
    sealed = legacyexport.freeze(base["source_commit"], base["release"], exported)
    report = identity(sealed) | {"model": wanted["model"], "limits": wanted["limits"], "status": "started"}
    (folder / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    with blind.workplace() as place:
        source, home = Path(place) / "source", Path(place) / "home"
        legacyexport.write(source, base["source_commit"], exported)
        try:
            began = time.monotonic()
            with relay.Relay(wanted, key, folder, closedbox.TOOLS, upstream) as way:
                options = ["--effort", wanted["effort"], "--max-budget-usd", str(wanted["limits"]["usd"])]
                try:
                    run = closedbox.session(source, home, way.port, prompt(), wanted["model"], wanted["limits"]["minutes"] * 60, options=options)
                    output, errors = run.stdout, run.stderr
                except subprocess.TimeoutExpired as e:
                    output, errors = (e.stdout or b"").decode(errors="replace"), "time limit"
            (folder / "events.jsonl").write_text(output)
            (folder / "stderr.txt").write_text(errors)
            changed = legacyexport.problems(source, sealed)
            way.lock.acquire(timeout=60)  # an answer that is still on its way
            report |= judge(folder, source, output, errors == "time limit") | {"seconds": round(time.monotonic() - began), "requests": way.count, "refused_by_relay": way.refused, "usd": round(way.spent, 4), "usd_is_upper_bound": way.estimated > 0, "source_changed": changed}
        finally:
            legacyexport.remove(source)
    valid = report["answer"] == "complete" and not (report["forbidden"] or report["problems"] or changed or key in output + errors)
    report["status"] = "valid" if valid else "not valid"
    (folder / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    return report


def judge(folder: Path, source: Path, output: str, stopped: bool = False) -> dict:
    end = next((e for e in blindprobe.events(output) if e.get("type") == "result"), {})
    complete = end.get("subtype") == "success" and not end.get("is_error")
    result = {"answer": "complete" if complete else f"none: {'time limit' if stopped else end.get('subtype', 'the session did not end')}", "turns": end.get("num_turns"), "forbidden": blindprobe.review(output, source),
              "files_read": len({c["input"].get("file_path") for c in blindprobe.calls(output)}), "problems": [], "counts": {}}
    if complete:
        (folder / "answer.txt").write_text(end["result"])
        try:
            found = findings.parse(end["result"])
        except ValueError as e:
            return result | {"problems": [f"no JSON: {type(e).__name__}"]}
        (folder / "findings.json").write_text(json.dumps(found, indent=1) + "\n")
        read = {os.path.relpath(source / c["input"].get("file_path", ""), source) for c in blindprobe.calls(output)}
        result["problems"] = findings.problems(found, source) or findings.unread(found, read)
        result["counts"] = {} if result["problems"] else findings.counts(found)
    return result


def request_facts(path: Path) -> dict:
    sent, answer = json.loads(path.read_text()), path.with_name(path.name.replace("request.json", "answer.txt")).read_text()
    starts = [json.loads(line[6:]) for line in answer.splitlines() if line.startswith("data: ") and '"message_start"' in line]
    return {"fields": sorted(sent), "model": sent["model"], "max_tokens": sent["max_tokens"], "tools": [t["name"] for t in sent["tools"]], "effort": sent.get("output_config", {}).get("effort"),
            "bytes": path.stat().st_size, "answered_by": [s["message"]["model"] for s in starts]}


def public_record(run: Path) -> dict:
    """What a reviewer needs to judge isolation and origin."""
    report, output = json.loads((run / "report.json").read_text()), (run / "events.jsonl").read_text()
    told = next((e for e in blindprobe.events(output) if e.get("subtype") == "init"), {})
    return {"report": report | {"export_sha256": "private"}, "session": {k: told.get(k) for k in ("tools", "mcp_servers", "model", "permissionMode")},
            "tool_calls": [[c["name"], c["input"].get("file_path")] for c in blindprobe.calls(output)], "requests": [request_facts(p) for p in sorted(run.glob("*-request.json"))],
            "raw_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(run.iterdir())}}


def show(report: dict) -> int:
    print(json.dumps({k: report[k] for k in ("status", "answer", "turns", "files_read", "seconds", "requests", "usd", "usd_is_upper_bound", "counts", "source_changed")}, indent=1))
    print(f"refused by the relay: {len(report['refused_by_relay'])}, forbidden attempts: {len(report['forbidden'])}, problems of form or citation: {len(report['problems'])}")
    return jobs.OK if report["status"] == "valid" else jobs.FAILED


def control_answer(_: dict) -> str:
    """One rule that applies, one that does not, one question: right in form and citations, without any claim to be complete."""
    def rule(name: str, effect: str, place: tuple, certainty: str) -> dict:
        return {"id": name, "title": "control", "effect": effect, "condition": "control", "action": "control", "fields": {}, "exceptions": [], "side_effects": [], "depends_on": [],
                "sources": [dict(zip(("file", "from", "to"), place))], "certainty": certainty, "intended": ""}
    return json.dumps({"rules": [rule("R1", "applies", CONTROL[0], "high"), rule("R2", "does not apply", CONTROL[1], "low")],
                       "questions": [{"text": "control", "sources": [dict(zip(("file", "from", "to"), CONTROL[1]))]}]})


def control(folder: Path) -> dict:
    """On the public export, through the real relay, to the stand-in."""
    turns = [[scriptedmodel.tool("Read", file_path=name) for name, _, _ in CONTROL], control_answer]
    with scriptedmodel.ScriptedModel(turns) as model:
        return session(folder, (), "control-key", lambda: http.client.HTTPConnection("127.0.0.1", model.port, timeout=60))


def new_folder() -> Path:
    folder = RUNS / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(mode=0o700, parents=True)
    return folder


def paid() -> int:
    used = [p for p in RUNS.glob("[0-9]*/report.json")] if RUNS.exists() else []
    reasons = [*evaluatorstore.problems(), *(["every approved run is used"] if len(used) >= settings()["runs"] else []),
               *(["there are changes that are not committed"] if legacyexport.git("status", "--porcelain") else [])]
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not reasons and not (re.fullmatch(r"[\w-]+", key) and relay.model_known(key, settings()["model"])):
        reasons = ["the provider does not accept the key for this model (nothing was used up)"]
    if reasons:
        print("refused: " + "; ".join(reasons), file=sys.stderr)
        return jobs.USAGE
    os.umask(0o077)
    return show(session(new_folder(), holdout(), key, relay.anthropic))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "run", "check", "record"])
    ap.add_argument("run", nargs="?")
    a = ap.parse_args()
    if a.action == "run":
        return paid()
    if a.action == "record":
        target = config.RESULTS / "blind" / f"discovery-{Path(a.run).name}.json"
        target.write_text(json.dumps(public_record(RUNS / Path(a.run).name), indent=1) + "\n")
        print(target)
        return jobs.OK
    with blind.workplace() as place:
        if a.action == "control":
            (Path(place) / "record").mkdir()
            return show(control(Path(place) / "record"))
        source, base = Path(place) / "source", blind.manifest()
        legacyexport.write(source, base["source_commit"], holdout())
        try:
            found = findings.problems(json.loads((RUNS / Path(a.run).name / "findings.json").read_text()), source)
        finally:
            legacyexport.remove(source)
    print(f"problems of form or citation: {len(found)}")
    return jobs.FAILED if found else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
