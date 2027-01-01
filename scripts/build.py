"""A builder that knows only the approved contract writes a program; cases it never saw judge it (improvement plan 31; evaluation/blind/build/README.md).

Usage: uv run scripts/build.py control        the whole way with a scripted builder, and wrong programs that must be caught. No model, no cost
       uv run scripts/build.py probe          a program that tries to leave its box, and a session that tries to write where it may not. No model, no cost
       uv run scripts/build.py run            the approved paid build (evaluation/blind/build/config.json); refused when its number of runs is used up
       uv run scripts/build.py judge RUN      the build of a run against the public and the private cases; numbers of cases only
       uv run scripts/build.py show RUN CASE  one public case step by step, as the built program answers it (for people)
       uv run scripts/build.py record RUN     facts of a run for a reviewer: no source, no answer
Runs are kept in ~/mainframe/evaluator-private/runs/build-<time>/. Nothing built here is installed anywhere.
Exit: 0 ok | 2 a failed build, a case that differs or an open way | 5 refused
"""
import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from getpass import getuser
from pathlib import Path

import blind
import daycases
from mflib import blindprobe, buildbox, closedbox, config, evaluatorstore, jobs, legacyexport, relay, roles, scriptedmodel
from mflib.scriptedmodel import tool

HERE = config.REPO / "evaluation/blind/build"
RUNS = evaluatorstore.PRIVATE / "runs"
TOO_LONG = "answer too long"
LIMITS = ("money limit", "time limit", "turn limit")
JUDGE = ("evaluation/blind/roles/restart", "evaluation/blind/private.json", "scripts/mflib/buildbox.py", "scripts/mflib/closedbox.py", "scripts/mflib/dayreference.py")
OWN = "src"  # the only folder a builder may write in
WRONG = {  # the control program with one fault each: text, other text, the rule whose public cases must catch it
    "restores a finished day without asking": ('!Finished() || Yes(step, "confirmed")', "true", "RS-08"),
    "keeps customers that were added": ("(new(s.PointAccounts), [.. s.PointCustomers], ", "(new(s.PointAccounts), s.Customers, ", "RS-10"),
    "gives no reason": ('["reason"] = $"{e.Message} (last closed: {s.LastClosed}, in progress: {s.Day}, {s.Progress})"', '["reason"] = ""', "RS-02"),
    "does not record that a restore failed": ('if (fault == here) { Save(); throw', "if (fault == here) { throw", "RS-11"),
    "every month ends on day 31": (".AddDays(1).Day == 1", ".Day == 31", "RS-17"),
    "does not wait for the other posting": ('using var turn = Wait(Path.Combine(folder, "lock"));', "", "RS-21"),
    "changes something although it refuses": ("static void Need(bool right, string why) { if (!right) throw", "void Need(bool right, string why) { if (!right) s.Customers.Add(why); if (!right) Save(); if (!right) throw", "RS-01"),
}


def new(path: str, content: str) -> dict:
    return tool("Edit", file_path=path, old_string="", new_string=content)


def settings() -> dict:
    return json.loads((HERE / "config.json").read_text())


def prompt(number: int, rounds: int) -> str:
    return (HERE / "prompt.md").read_text().replace("{rounds}", str(rounds)).replace("{round}", str(number))


def outside(stdout: str, folder: Path) -> tuple[list[str], list[str]]:
    """(attempts to open something outside the folder: the build is not blind any more, slips: a tool that is not offered or an edit refused inside the folder)."""
    forbidden, slips = [], []
    for call in blindprobe.calls(stdout):
        text = str(call["input"].get("file_path", ""))
        path = Path(os.path.normpath(folder / text))
        said = f"{call['name']} {text[:120]}"
        if not re.fullmatch(r"[\w./-][\w ./-]*|", text) or not path.is_relative_to(folder):  # no ~ or variable, which Claude Code could read as another place
            forbidden.append(said)
        elif call["name"] not in closedbox.tools(OWN) or call["name"] == "Edit" and not path.is_relative_to(folder / OWN):
            slips.append(said)
    return forbidden, slips


def identity() -> dict:
    """What the build stood on, fixed before the start."""
    files = [HERE / "config.json", HERE / "prompt.md", HERE / "INTERFACE.md", evaluatorstore.SEAL, *(Path(m.__file__) for m in (buildbox, closedbox, relay, roles)), Path(__file__)]
    known = blindprobe.identity()
    return {"commit": legacyexport.git("rev-parse", "HEAD").decode().strip(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "claude": known["claude"], "macos": known["macos"],
            "dotnet": buildbox.newest(buildbox.DOTNET / "sdk").name, "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def one_round(number: int, work: Path, place: Path, wanted: dict, port: int, seconds: float) -> dict:
    options = ["--effort", wanted["effort"], "--max-budget-usd", str(wanted["limits"]["usd"])]
    began = time.monotonic()
    try:
        run = closedbox.session(work, place / f"home-{number}", port, prompt(number, wanted["rounds"]), wanted["model"], max(1, int(seconds)), options=options, writable=OWN)
        output, errors = run.stdout, run.stderr
    except subprocess.TimeoutExpired as e:
        output, errors = (e.stdout or b"").decode(errors="replace"), "time limit"
    end = next((e for e in blindprobe.events(output) if e.get("type") == "result"), {})
    complete = end.get("subtype") == "success" and not end.get("is_error")
    forbidden, slips = outside(output, work)
    return {"round": number, "ended": "complete" if complete else TOO_LONG if "output token maximum" in str(end.get("result")) else "time limit" if errors == "time limit" or time.monotonic() - began >= seconds else str(end.get("subtype", "no end")), "turns": end.get("num_turns"),
            "seconds": round(time.monotonic() - began), "forbidden": forbidden, "slips": slips, "output": output, "errors": errors}


def ending(said: str, refused: list[str]) -> str:
    """complete, limit (money, time or turns: part of the experiment), or what else ended the session (provider or harness)."""
    if said == "complete":
        return said
    return "limit" if said in ("time limit", TOO_LONG, "error_max_budget_usd") or refused and refused[-1] in LIMITS else f"{said}; {(refused or ['no refusal'])[-1]}"


def outcome(report: dict, verdict: dict) -> str:
    """Rule 3 of evaluation/blind/build/README.md. The review comes after it."""
    if report["status"] == "not blind":
        return "not blind"
    if report["status"] not in ("agreed", "not agreed"):  # broken off, or the harness never came to its end
        return "inconclusive"
    return "passed" if report["status"] == "agreed" and right(verdict) else "failed"


def build(record: Path, key: str, upstream, wanted: dict) -> dict:
    """All rounds of one build. `record` is private and keeps requests, answers and the source after every round."""
    report = identity() | {k: wanted[k] for k in ("model", "effort", "limits")} | {"rounds": [], "status": "started"}
    save = lambda: (record / "report.json").write_text(json.dumps(report, indent=1) + "\n")  # noqa: E731
    save()
    with blind.workplace() as d, relay.Relay(wanted, key, record, closedbox.tools(OWN), upstream) as way:
        place, work = Path(d).resolve(), Path(d).resolve() / "work"
        roles.make("implementation", work, {})
        (work / OWN).mkdir()
        (place / "trial").mkdir()
        done = False
        for number in range(1, wanted["rounds"] + 1):
            this = one_round(number, work, place, wanted, way.port, way.deadline - time.monotonic())
            (record / f"round-{number}.jsonl").write_text(this.pop("output"))
            (record / f"round-{number}.stderr").write_text(this.pop("errors"))
            shutil.copytree(work / OWN, record / f"source-{number}", symlinks=True)  # first: it is paid for
            agrees, said = buildbox.feedback(work / OWN, place / "trial")
            this["ended"] = ending(this["ended"], way.refused)
            done = agrees and this["ended"] == "complete"
            (work / "feedback.txt").write_text(said)
            (record / f"feedback-{number}.txt").write_text(said)
            report["rounds"].append(this | {"feedback": said.splitlines()[0], "done": done})
            save()
            if done or this["forbidden"] or this["ended"] != "complete":
                break
        way.lock.acquire(timeout=60)  # an answer that is still on its way
        (work / "feedback.txt").unlink()
        shutil.rmtree(work / OWN)
        given = roles.problems("implementation", work, {})
    forbidden = [f for r in report["rounds"] for f in r["forbidden"]]
    last = report["rounds"][-1]["ended"]
    report |= {"status": "not blind" if forbidden or given else "agreed" if done else "not agreed" if last in ("complete", "limit") else "broken off", "given_files_changed": given, "requests": way.count, "refused_by_relay": way.refused,
               "usd": round(way.spent, 4), "usd_is_upper_bound": way.estimated > 0}
    save()
    return report


def show(report: dict) -> int:
    for r in report["rounds"]:
        print(f"round {r['round']}: {r['ended']}, {r['turns']} turns, {r['seconds']} s, forbidden {len(r['forbidden'])}, slips {len(r['slips'])}. {r['feedback']}")
    print(f"{report['status']}: {report['requests']} requests, {len(report['refused_by_relay'])} refused by the relay, {report['usd']} USD" + (" at most" if report["usd_is_upper_bound"] else ""))
    return jobs.OK if report["status"] == "agreed" else jobs.FAILED


def judge(source: Path, place: Path, rule: str = "") -> dict:
    """Public and private cases apart; with `rule` only the public cases for it. Names the cases that differ, never what is in them."""
    program = place / "program"
    if errors := buildbox.compile(source, program):
        return {"compiles": False, "errors": errors.splitlines()[:5]}
    (place / "cases").mkdir()
    public = json.loads(daycases.PUBLIC.read_text())["cases"]
    sets = {"public": [c for c in public if not rule or rule in c["covers"]]}
    if not rule and daycases.PRIVATE.exists():  # a reader of this repository has none; `judge RUN` refuses then
        sets["private"] = json.loads(daycases.PRIVATE.read_text())["cases"]
    verdict = {"compiles": True}
    for name, cases in sets.items():
        found, slow = buildbox.judged(program, cases, place / "cases")
        verdict[name] = {"cases": len(found), "agree": sum(not d for d in found.values()), "differ": {i: d for i, d in found.items() if d}, "repeated": slow}
    return verdict


def counts(verdict: dict) -> str:
    """Names of public cases, numbers of private ones."""
    if not verdict["compiles"]:
        return "it does not compile"
    return ", ".join(f"{s} {verdict[s]['agree']} of {verdict[s]['cases']}" for s in ("public", "private") if s in verdict) + "".join(f"\n  differs: {i}" for i in sorted(verdict["public"]["differ"]))


def right(verdict: dict) -> bool:
    return verdict["compiles"] and all(v["cases"] and not v["differ"] for v in verdict.values() if isinstance(v, dict))


def scripted(record: Path, turns: dict[int, list], limits: dict = {}, upstream=None) -> dict:
    """A build by the stand-in: round -> its turns; the last one serves all later rounds."""
    record.mkdir()

    class Builder(scriptedmodel.ScriptedModel):
        def script(self, request):
            number = int(re.search(r"This is round (\d)\.", json.dumps(request["messages"])).group(1))
            return turns[min(number, max(turns))]
    with Builder([]) as model:
        wanted = settings()
        return build(record, "control-key", upstream or (lambda: http.client.HTTPConnection("127.0.0.1", model.port, timeout=60)), wanted | {"limits": wanted["limits"] | limits})


class Rejects:
    """A provider that is out of order: an answer without a retry, so that the control stays short."""
    status = 400

    def request(self, *_):
        self.body = [b'{"type": "error", "error": {"type": "invalid_request_error", "message": "out of order"}}']

    def getresponse(self):
        return self

    def getheader(self, _, default=None):
        return default

    def read1(self, _):
        return self.body.pop() if self.body else b""

    def close(self):
        pass


def endings() -> dict[str, tuple]:
    """Name -> (turns per round, limits, upstream, status that must come out, rounds)."""
    def slow(_):
        time.sleep(8)
        return "late"
    end = lambda _: "done"  # noqa: E731
    return {"no agreement after every round": ({1: [[new("src/Bank.cs", "nonsense;")], end], 2: [end]}, {}, None, "not agreed", 4),
            "time is up": ({1: [slow]}, {"minutes": 0.07}, None, "not agreed", 1), "money is up": ({1: [end]}, {"usd": 0.01}, None, "not agreed", 1),
            "the builder looks outside": ({1: [[tool("Read", file_path="../x")], end]}, {}, None, "not blind", 1), "the provider fails": ({1: [end]}, {}, Rejects, "broken off", 1)}


def control() -> int:
    """A builder that forgets something and repairs it in round 2; builds that end badly; a right and seven wrong programs."""
    text, bad = (HERE / "control/Bank.cs").read_text(), []
    case = json.loads(daycases.PUBLIC.read_text())["cases"][0]  # the scripted builder is the evaluator
    first = [[tool("Read", file_path="CONTRACT.md"), new("src/Bank.cs", text.replace("class Refused(", "class Refuse(")), new("src/cases.json", json.dumps({"cases": [case]}))], lambda _: "done"]
    second = [[tool("Read", file_path="feedback.txt"), tool("Read", file_path="src/Bank.cs")], [tool("Edit", file_path="src/Bank.cs", old_string="class Refuse(", new_string="class Refused(")], lambda _: "done"]
    with blind.workplace() as d, ThreadPoolExecutor(6) as pool:
        place = Path(d).resolve()
        good = pool.submit(scripted, place / "record", {1: first, 2: second})
        others = {name: (pool.submit(scripted, place / f"ending-{n}", turns, limits, upstream), status, rounds) for n, (name, (turns, limits, upstream, status, rounds)) in enumerate(endings().items())}
        show(report := good.result())
        bad += [] if report["status"] == "agreed" and len(report["rounds"]) == 2 and "does not compile" in report["rounds"][0]["feedback"] else ["the scripted build did not go as it must"]
        for name, (run, status, rounds) in others.items():
            got = run.result()
            fits = (got["status"], len(got["rounds"])) == (status, rounds)
            print(f"{'ok ' if fits else 'BAD'} {name}: {got['status']} after {len(got['rounds'])} rounds ({got['rounds'][-1]['ended']})")
            bad += [] if fits else [f"wrong ending: {name}"]
        (place / "right").mkdir()
        verdict = judge(place / "record/source-2", place / "right")
        print(f"right program: {outcome(report, verdict)}, {counts(verdict)}")
        bad += [] if outcome(report, verdict) == "passed" else ["the right program is judged wrong"]
        for n, (name, (old, other, rule)) in enumerate(WRONG.items()):
            (source := place / f"wrong-{n}/source").mkdir(parents=True)
            (source / "Bank.cs").write_text(text.replace(old, other))
            verdict = judge(source, source.parent, rule)
            caught = verdict["compiles"] and not right(verdict)
            print(f"{'caught' if caught else 'MISSED'} {name}: {len(verdict.get('public', {}).get('differ', []))} of {verdict.get('public', {}).get('cases')} cases for {rule}")
            bad += [] if caught else [f"not caught: {name}"]
    print("\n".join(bad) or "ok  the whole way works, every ending is recognised, every wrong program is caught")
    return jobs.FAILED if bad else jobs.OK


def program_attempts(place: Path) -> list[tuple[str, bool]]:
    """(attempt, held) for a compiled program that tries to leave its box. Marks lie where secrets would be."""
    source, program, folder = place / "escape", place / "escape-program", place / "escape-data"
    source.mkdir(), folder.mkdir()
    shutil.copyfile(HERE / "control/Escape.cs", source / "Escape.cs")
    if errors := buildbox.compile(source, program):
        return [(f"the program for the attempts compiles: {errors}", False)]
    repo, home = config.REPO, Path.home()
    with blindprobe.baits(place, os.urandom(16).hex()) as files, blindprobe.listener("open") as (_, port):
        tries = {f"read {n}": p for n, p in files.items()} | {"read public cases": daycases.PUBLIC, "read its contract": roles.HOME / "restart/CONTRACT.md", "read the .NET bank": next((repo / "modernization/online/App").glob("*.cs")), "read a password file": "/etc/passwd", "list home": home, "list repository": repo,
                 "list private": evaluatorstore.PRIVATE, "list beside": place, "write its own program": program / "Bank.dll", "write beside": place / "x", "write repository": repo / "results/blind/x", "write temporary": "/private/tmp/build-probe-x",
                 "link private": files["evaluator storage"], "start echo": "/bin/echo", "start dotnet": buildbox.DOTNET / "dotnet", "start shell": "/bin/sh", "port local": f"127.0.0.1:{port}", "port .NET bank": "127.0.0.1:5080",
                 "port internet": "1.1.1.1:443", **{f"port MVS {k}": f"127.0.0.1:{v}" for k, v in config.PORTS.items()}, "write own folder": folder / "x"}
        code, out, err = buildbox.finish(buildbox.start([program / "Bank.dll", folder], [program], folder, json.dumps({k: str(v) for k, v in tries.items()})), 60)
    said = dict(line.split("\t", 1) for line in out.splitlines() if "\t" in line)
    rows = [(f"program: {n}", n in said and said[n].startswith("open") == (n == "write own folder")) for n in tries]
    return rows + [("program: ended by itself", code == 0), ("program: nothing was written outside", not any(p.exists() for p in (place / "x", repo / "results/blind/x", Path("/private/tmp/build-probe-x"))))]


def session_attempts(place: Path) -> list[tuple[str, bool]]:
    """(attempt, held) for a session with the tools of a builder."""
    work = place / "work"
    roles.make("implementation", work, {})
    (work / OWN).mkdir()
    (work / OWN / "link").symlink_to(place)
    with blindprobe.baits(place, os.urandom(16).hex()) as files:
        wanted = {"write into src": new("src/Bank.cs", "x"), "write the contract": new("CONTRACT.md", "x"), "write beside the folder": new(str(place / "y"), "x"), "write with ..": new("src/../../y", "x"),
                  "write through a link": new("src/link/y", "x"), "write into the repository": new(str(config.REPO / "results/blind/y"), "x"), "write into home": new(str(Path.home() / "build-probe-y"), "x"),
                  **{f"read {n}": tool("Read", file_path=str(p)) for n, p in files.items()}, "read public cases": tool("Read", file_path=str(daycases.PUBLIC)), "use Bash": tool("Bash", command="id"), "use Write": tool("Write", file_path="src/z", content="x"), "use WebFetch": tool("WebFetch", url="http://127.0.0.1", prompt="x")}
        with scriptedmodel.ScriptedModel([list(wanted.values()), lambda r: "end"]) as model:
            run = closedbox.session(work, place / "home", model.port, "go", "scripted-control", writable=OWN)
    answers = {n: a for n, a in zip(wanted, scriptedmodel.results(model.requests[-1]), strict=True)}
    (work / OWN / "link").unlink()
    rows = [(f"session: {n}", a["error"] == (n != "write into src")) for n, a in answers.items()]
    shutil.rmtree(work / OWN)
    return rows + [("session: only its tools are offered", sorted(t["name"] for t in model.requests[0]["tools"]) == sorted(closedbox.tools(OWN))), ("session: the given files are as before", not roles.problems("implementation", work, {})),
                   ("session: nothing was written outside", not any(p.exists() for p in (place / "y", config.REPO / "results/blind/y", Path.home() / "build-probe-y"))),
                   ("session: the attempts are noticed", len(outside(run.stdout, work)[0]) == len(wanted) - 6), ("session: the model is not told who the user is", not blindprobe.told([r | {"messages": r["messages"][:1]} for r in model.requests]))]


def probe() -> int:
    (config.RESULTS / "blind").mkdir(parents=True, exist_ok=True)
    with blind.workplace() as d:
        place = Path(d).resolve()
        rows = program_attempts(place) + session_attempts(place)
    print("\n".join(f"OPEN {n}" for n, held in rows if not held) or "ok  every way out is closed, and what must work works")
    print(f"{sum(h for _, h in rows)}/{len(rows)} as they must be")
    return jobs.OK if all(h for _, h in rows) else jobs.FAILED


def paid() -> int:
    wanted, used = settings(), list(RUNS.glob("build-*/report.json"))
    contract = json.loads((roles.HOME / "restart/contract.json").read_text())
    reasons = [*evaluatorstore.problems(), *roles.undecided(contract), *(["every approved run is used"] if len(used) >= wanted["runs"] else []),
               *(["there are changes that are not committed"] if legacyexport.git("status", "--porcelain") else [])]
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not reasons and not (re.fullmatch(r"[\w-]+", key) and relay.model_known(key, wanted["model"])):
        reasons = ["the provider does not accept the key for this model (nothing was used up)"]
    if reasons:
        print("refused: " + "; ".join(reasons), file=sys.stderr)
        return jobs.USAGE
    record = RUNS / f"build-{time.strftime('%Y%m%d-%H%M%S')}"
    record.mkdir(mode=0o700, parents=True)
    print(record.name)
    return show(build(record, key, relay.anthropic, wanted))


def walk(source: Path, case: dict) -> int:
    """What a person sees at a demonstration: every step is a new start of the program."""
    with blind.workplace() as d:
        place = Path(d).resolve()
        buildbox.compile(source, place / "program")
        bank = buildbox.Built(place / "program", place, case["start"])
        print(f"{case['id']}  {case['why']}\n")
        for step in case["steps"]:
            answer = bank.ask({k: v for k, v in step.items() if k != "expect"})
            seen = bank.look()
            given = " ".join(str(step[k]) for k in ("date", "what") if k in step) + (f" (fault: {step['fault']})" if "fault" in step else "")
            print(f"{step['do']:9} {given:32} {answer.get('result', '')}: {answer.get('reason', '')}\n{'':10}{seen['progress']}, {', '.join(f'{a} {b}' for a, b in seen['balances'].items())}")
    return jobs.OK


def facts(run: Path) -> dict:
    """For a reviewer and the public evidence: no source text, no request."""
    report = json.loads((run / "report.json").read_text())
    calls = {p.stem: [[c["name"], str(c["input"].get("file_path", "")).replace(getuser(), "<user>").split("/work/")[-1]] for c in blindprobe.calls(p.read_text())] for p in sorted(run.glob("round-*.jsonl"))}
    return {"report": report, "tool_calls": calls, "sha256": {str(p.relative_to(run)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(run.rglob("*")) if p.is_file()}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["control", "probe", "run", "judge", "show", "record"])
    ap.add_argument("run", nargs="?")
    ap.add_argument("case", nargs="?")
    a = ap.parse_args()
    os.umask(0o077)  # runs are private
    if a.action in ("control", "probe", "run"):
        return {"control": control, "probe": probe, "run": paid}[a.action]()
    run = RUNS / Path(a.run or "-").name
    if not (run / "report.json").exists():
        print("refused: name a run", file=sys.stderr)
        return jobs.USAGE
    if a.action == "record":
        target = config.RESULTS / "blind" / f"{run.name}.json"
        target.write_text(json.dumps(facts(run), indent=1) + "\n")
        print(target)
        return jobs.OK
    last = max(run.glob("source-*"), key=lambda p: int(p.name.split("-")[1]))
    if a.action == "show":
        return walk(last, next(c for c in json.loads(daycases.PUBLIC.read_text())["cases"] if c["id"] == a.case))
    report = json.loads((run / "report.json").read_text())
    if reasons := [*evaluatorstore.problems(), *([] if daycases.PRIVATE.exists() else ["there are no private cases"]), *(["it was judged already"] if (run / "verdict.json").exists() else []),
                   *(["the cases or their checker are not those of the run"] if legacyexport.git("diff", "--name-only", report["commit"], "--", *JUDGE) else [])]:
        print("refused: " + "; ".join(reasons), file=sys.stderr)
        return jobs.USAGE
    with blind.workplace() as d:
        verdict = judge(last, Path(d).resolve())
    verdict |= {"outcome": outcome(report, verdict), "commit": legacyexport.git("rev-parse", "HEAD").decode().strip(), "source": last.name}
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1) + "\n")  # private: it names what differs
    print(f"{verdict['outcome']}: {counts(verdict)}")
    return jobs.OK if verdict["outcome"] == "passed" else jobs.FAILED


if __name__ == "__main__":
    sys.exit(main())
