"""Compiles a program that an agent wrote and runs it, both in the closed box of plan 24: no network, no file of the user, no other program.

Only the .cs files are taken, and the compiler is called directly: no project file or script of the builder is ever carried out.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import closedbox, dayreference

DOTNET = Path("/usr/local/share/dotnet")
USINGS = ("System", "System.IO", "System.Linq", "System.Collections.Generic", "System.Threading", "System.Threading.Tasks")
RUNTIME = {"runtimeOptions": {"tfm": "net10.0", "framework": {"name": "Microsoft.NETCore.App", "version": "10.0.0"}}}
FIELDS = ("balances", "customers", "progress", "day", "last_closed", "confirmations", "history", "permanent", "rejected")
SECONDS = 10
RESULTS = ("accepted", "failed", "refused")  # the order in which two postings at once are reported


def newest(folder: Path) -> Path:
    return max(folder.glob("10.*"), key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)])


def start(command: list, readable: list[Path], writable: Path, text: str = "") -> subprocess.Popen:
    """Only dotnet can be started in this box, and it cannot start anything itself. Port 9 leads nowhere."""
    env = closedbox.environment(writable, 9) | {"DOTNET_NOLOGO": "1", "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_EnableDiagnostics": "0"}
    profile = closedbox.profile([DOTNET, *readable], [writable], [DOTNET / "dotnet"], 9)
    process = subprocess.Popen([closedbox.SANDBOX, "-p", profile, str(DOTNET / "dotnet"), "exec", *map(str, command)], cwd=writable, env=env, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
    process.given = text
    return process


def finish(process: subprocess.Popen, seconds: int = SECONDS) -> tuple[int | str, str, str]:
    try:
        out, err = process.communicate(process.given, timeout=seconds)
        return process.returncode, out, err
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        return "time limit", "", ""


def compile(source: Path, program: Path) -> str:
    """Makes `program`/Bank.dll from the .cs files directly in `source`; returns the errors, nothing when it worked."""
    program.mkdir()
    files = sorted(p for p in source.glob("*.cs") if p.is_file() and not p.is_symlink())
    if not files:
        return "there is no .cs file in src/"
    (program / "in").mkdir()
    for f in files:
        shutil.copyfile(f, program / "in" / f.name)
    (program / "in/Usings.g.cs").write_text("".join(f"global using {n};\n" for n in USINGS))
    (program / "Bank.runtimeconfig.json").write_text(json.dumps(RUNTIME))
    references = (newest(DOTNET / "packs/Microsoft.NETCore.App.Ref") / "ref/net10.0").glob("*.dll")
    command = [newest(DOTNET / "sdk") / "Roslyn/bincore/csc.dll", "-nologo", "-noconfig", "-nostdlib", "-nullable:enable", "-deterministic", f"-out:{program / 'Bank.dll'}",
               *(f"-r:{r}" for r in sorted(references)), *sorted((program / "in").glob("*.cs"))]
    code, out, err = finish(start(command, [], program), 120)
    lines = [line.replace(f"{program / 'in'}/", "") for line in (out + err).splitlines()]
    return "" if code == 0 else "\n".join(([line for line in lines if "error" in line] or lines)[:40]) or f"the compiler ended with {code}"


class Built:
    """A bank for dayreference.differences: every step is a new start of the program, and so is every look at it."""

    def __init__(self, program: Path, place: Path, start_state: dict):
        self.program, self.folder = program, Path(tempfile.mkdtemp(dir=place))
        self.starts = 0
        self.ask({"do": "start", "accounts": {}, "customers": [], "last_closed": ""} | start_state)
        self.state = self.look()

    def launch(self, step: dict) -> subprocess.Popen:
        self.starts += 1
        return start([self.program / "Bank.dll", self.folder], [self.program], self.folder, json.dumps(step))

    def answer(self, process: subprocess.Popen) -> dict:
        code, out, err = finish(process)
        try:
            said = json.loads(out) if code == 0 else None
        except ValueError:
            said = None
        return said if isinstance(said, dict) else {"result": f"no answer (exit {code}): {(err or out).strip()[:300]}"}

    def ask(self, step: dict) -> dict:
        return self.answer(self.launch(step))

    def look(self) -> dict:
        said = self.ask({"do": "see"})
        return {f: said.get(f, said.get("result", "missing")) for f in FIELDS}

    def see(self) -> dict:
        return self.state

    def judged(self, said: dict) -> str:
        result = str(said.get("result", ""))
        return f"{result} without a reason" if result in ("refused", "failed") and not str(said.get("reason") or "").strip() else result

    def do(self, step: dict):
        step = {k: v for k, v in step.items() if k != "expect"}
        if step["do"] == "post twice":
            both = [self.launch(step | {"do": "post"}) for _ in range(2)]
            with ThreadPoolExecutor(2) as pool:  # both are fed and read at the same time
                result = sorted((self.judged(a) for a in pool.map(self.answer, both)), key=lambda r: RESULTS.index(r) if r in RESULTS else 9)
        else:
            result = self.judged(self.ask(step))
        self.state = self.look()
        return result


def differences(program: Path, cases: list[dict], place: Path) -> dict[str, list[str]]:
    """Case -> what the program shows otherwise. A case in a wrong form is a difference too."""
    def one(case: dict) -> list[str]:
        try:
            return dayreference.differences(case, lambda state: Built(program, place, state))
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            return [f"{case.get('id') if isinstance(case, dict) else case}: the case has a wrong form: {type(e).__name__} {e}"]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        found = list(pool.map(one, cases))
    return {str(c.get("id", n)) if isinstance(c, dict) else str(n): f for n, (c, f) in enumerate(zip(cases, found, strict=True), 1)}


def judged(program: Path, cases: list[dict], place: Path) -> tuple[dict[str, list[str]], list[str]]:
    """(differences, cases that were repeated alone because a start took too long)."""
    found = differences(program, cases, place)
    slow = [i for i, d in found.items() if any("exit time limit" in x for x in d)]
    for case in (c for c in cases if c["id"] in slow):
        found |= differences(program, [case], place)
    return found, slow


def own_cases(source: Path) -> tuple[list, str]:
    """The builder's own cases, or why there are none."""
    try:
        cases = json.loads((source / "cases.json").read_text())["cases"]
        if not isinstance(cases, list) or not cases:
            return [], "src/cases.json holds no cases"
        return (cases, "") if len({c["id"] for c in cases}) == len(cases) else ([], "src/cases.json has two cases with the same id")
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [], f"src/cases.json can not be used: {type(e).__name__}"


def feedback(source: Path, place: Path) -> tuple[bool, str]:
    """What the builder is told after a round: compiler errors and its own cases, nothing else. True when the work is done."""
    began, program = time.monotonic(), Path(tempfile.mkdtemp(dir=place)) / "program"
    if errors := compile(source, program):
        return False, f"It does not compile:\n{errors}\n"
    cases, problem = own_cases(source)
    if problem:
        return False, f"It compiles. {problem}\n"
    found = differences(program, cases, place)
    wrong = [d for ds in found.values() for d in ds]
    text = f"It compiles. {sum(not d for d in found.values())} of {len(cases)} of your own cases agree ({time.monotonic() - began:.0f} s).\n"
    return not wrong, text + "".join(f"{w}\n" for w in wrong[:60])
