"""Runs one QA check on a clean snapshot of a commit; the check can write nowhere but in its own output folder.

Usage: uv run scripts/qarun.py COMMIT CHECK [NAME] [--copy a|b|c]
CHECK: offline              scripts/offline.py
       modern NAME          the banking cases on one modern version (modernization/banking/implementations.json)
       dotnet [CASE]        the workflow cases on the .NET online bank (scripts/equivalence.py --impl dotnet)
       pages [CASE]         the workflow cases through its browser pages (scripts/equivalence.py --impl web)
       web [PART]           the .NET online bank as a running web application (scripts/webtest.py)
       online SCENARIO      3270 scenario on a staging copy of MVS
       workflow CASE        workflow case of the online contract (scripts/equivalence.py), on a staging copy
       bank CASE            banking case on a staging copy of MVS
       regress SUITE        compile and run regression on a staging copy of MVS
Output: results/qa/<commit>-<time>-<check>/ with source/ (the snapshot), output/ (all evidence) and report.json. The macOS sandbox refuses every other write,
and every connection except to the ports of the chosen staging copy (pages, web: except to the port of the application it starts). If it cannot be used, nothing runs. Limits: docs/RUNBOOK.md, "Independent QA".
Exit: 0 passed and the source is unchanged | 2 failed, or the source changed (INVALID) | 5 refused
"""
import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import staging
import webbank
import webtest
from mflib import config, jobs

SANDBOX = "/usr/bin/sandbox-exec"
DEVICES = "".join(f'(literal "/dev/{d}")' for d in ("null", "tty", "dtracehelper"))
SERVICES = "".join(f'(global-name "com.apple.{n}")' for n in (  # Keychain, user names, log: what the checks need of macOS
    "SecurityServer", "securityd.xpc", "system.opendirectoryd.libinfo", "system.opendirectoryd.membership", "system.logger", "system.notification_center"))
OTHER_PROGRAMS = f"(deny job-creation)(deny signal)(allow signal (target same-sandbox))(deny lsopen)(deny appleevent-send)(deny mach-lookup)(allow mach-lookup {SERVICES})"
RUNNER = ("qarun.py", "staging.py", "webbank.py", "webtest.py", "mflib/config.py")  # these decide what a check may reach
OFFLINE = {"offline": ["offline.py"], "modern": ["banktest.py", "--impl"], "dotnet": ["equivalence.py", "--impl", "dotnet"], "pages": ["equivalence.py", "--impl", "web"], "web": ["webtest.py"]}
OWN_PORT = {"pages": webbank.PORT, "web": webtest.PORT}
NAME_IS_OPTIONAL = {"dotnet", "pages", "web"}
BUILT = [f"modernization/{d}" for d in ("banking/csharp/semantic/bin", "banking/csharp/semantic/obj", "banking/java/semantic/out", "banking/rust/semantic/target", "online/artifacts")]  # compiler output, no source
ON_MVS = {"online": ["onlinetest.py"], "workflow": ["equivalence.py"], "bank": ["banktest.py"], "regress": ["regress.py"]}


def git(*args: str, cwd: Path = config.REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def snapshot(commit: str, target: Path) -> None:
    """A clone of its own, so that nothing in it can reach the working tree or the history of this repository."""
    git("clone", "-q", "--no-checkout", "--no-hardlinks", str(config.REPO), str(target))
    git("checkout", "-q", "--detach", commit, cwd=target)
    for folder in BUILT:
        (target / folder).mkdir(parents=True, exist_ok=True)


def fingerprint(folder: Path, *skip: str) -> str:
    """Checksum over path, kind, mode and content of everything in the snapshot except compiler output and `skip`."""
    total, built = hashlib.sha256(), [folder / d for d in (*BUILT, *skip)]
    for path in sorted(folder.rglob("*")):
        if any(path.is_relative_to(d) for d in built):
            continue
        content = os.readlink(path).encode() if path.is_symlink() else path.read_bytes() if path.is_file() else b""
        total.update(f"{path.relative_to(folder)} {path.lstat().st_mode} {hashlib.sha256(content).hexdigest()}\n".encode())
    return total.hexdigest()


def profile(writable: list[Path], ports: list[int], own_port: int = 0) -> str:
    """Sandbox rules. Only what is named is open: forbidding single ports after "all of localhost" proved unreliable (some runs let them through)."""
    folders = " ".join(f'(subpath "{p.resolve()}")' for p in writable)
    reachable = "".join(f'(allow network-outbound (remote ip "localhost:{port}"))' for port in ports)
    if own_port:
        reachable += "".join(f'(allow network-{what} (local ip "localhost:{own_port}"))' for what in ("bind", "inbound")) + f'(allow network-outbound (remote ip "localhost:{own_port}"))'
    return f'(version 1)(allow default)(deny file-write*)(allow file-write* {folders} {DEVICES})(deny network*){reachable}{OTHER_PROGRAMS}'


def confined(command: list[str], source: Path, output: Path, log: Path, copy: str = "", own_port: int = 0) -> int:
    """Runs `command`; with a staging copy it may also use that copy's lock files and ports, with `own_port` start a server there."""
    locks = [staging.ROOT / copy / "locks"] if copy else []
    ports = [port + staging.SHIFT[copy] for port in config.PORTS.values()] if copy else []
    (output / "tmp").mkdir(parents=True, exist_ok=True)
    tmp = output / "tmp"
    env = os.environ | {"MF_RESULTS": str(output), "MF_LOCK_DIR": str(output / "locks"), "TMPDIR": str(output / "tmp"), "MF_QA": "1",
                        "PYTHONPYCACHEPREFIX": str(output / "tmp/pycache"), "GIT_OPTIONAL_LOCKS": "0",
                        "UV_CACHE_DIR": str(tmp / "uv"), "UV_PROJECT_ENVIRONMENT": str(tmp / "venv"), "CARGO_HOME": str(tmp / "cargo"),
                        "DOTNET_CLI_HOME": str(tmp), "NUGET_PACKAGES": str(tmp / "nuget"), "MSBUILDDISABLENODEREUSE": "1"}
    with open(log, "w") as out:
        return subprocess.run([SANDBOX, "-p", profile([output, *locks, *(source / d for d in BUILT)], ports, own_port), *command], cwd=source, env=env, stdout=out, stderr=subprocess.STDOUT).returncode


def sandbox_works(folder: Path) -> bool:
    """Proof before every run: a write inside the output folder works, one beside it and a connection to a listener of this process fail."""
    inside, outside = folder / "output/probe", folder / "probe"
    code = confined(["/bin/sh", "-c", 'echo x > "$1" || exit 9; echo x > "$2" && exit 8; exit 0', "sh", str(inside), str(outside)], folder, folder / "output", folder / "probe.log")
    with socket.create_server(("127.0.0.1", 0)) as server:
        connect = f"import socket, sys\ntry: socket.create_connection(('127.0.0.1', {server.getsockname()[1]}), 5)\nexcept PermissionError: sys.exit(7)"
        refused = confined([sys.executable, "-c", connect], folder, folder / "output", folder / "probe-net.log") == 7
    return code == 0 and refused and inside.exists() and not outside.exists()


def command(check: str, name: str, copy: str, source: Path) -> list[str]:
    scripts = source / "scripts"
    if check in OFFLINE:
        return [sys.executable, str(scripts / OFFLINE[check][0]), *OFFLINE[check][1:], *([name] if name else [])]
    return [sys.executable, str(scripts / "staging.py"), "--name", copy, "run", *ON_MVS[check], *([name] if name else [])]


def run(commit: str, check: str, name: str, copy: str) -> int:
    commit = git("rev-parse", "--verify", f"{commit}^{{commit}}")
    folder = (config.RESULTS / "qa").resolve() / f"{commit[:7]}-{time.strftime('%Y%m%d-%H%M%S')}-{'-'.join(filter(None, [check, name]))}"
    source, output = folder / "source", folder / "output"
    output.mkdir(parents=True)
    snapshot(commit, source)
    if not sandbox_works(folder):
        print(f"refused: the sandbox does not confine this process; see {folder}/probe*.log", file=sys.stderr)
        return jobs.USAGE
    before, source_sha256 = fingerprint(source), fingerprint(source, ".git")  # the second is the same for every run of this commit
    code = confined(command(check, name, copy, source), source, output, output / "check.log", "" if check in OFFLINE else copy, OWN_PORT.get(check, 0))
    unchanged = fingerprint(source) == before
    verdict = "INVALID: THE SOURCE CHANGED" if not unchanged else "PASS" if code == 0 else "FAIL"
    runner = b"".join((Path(__file__).parent / name).read_bytes() for name in RUNNER)
    report = {"commit": commit, "check": " ".join(filter(None, [check, name])), "where": "Mac, offline" if check in OFFLINE else f"MVS, staging copy {copy}",
              "exit": code, "verdict": verdict, "source_sha256": source_sha256, "runner_sha256": hashlib.sha256(runner).hexdigest(),
              "log_sha256": hashlib.sha256((output / "check.log").read_bytes()).hexdigest()}
    (folder / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    print("".join(f"  {line}\n" for line in (output / "check.log").read_text().splitlines()[-12:]) + f"{verdict}  {report['check']}  commit {commit[:7]}  {folder}")
    return jobs.OK if verdict == "PASS" else jobs.FAILED


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commit")
    ap.add_argument("check", choices=[*OFFLINE, *ON_MVS])
    ap.add_argument("name", nargs="?", default="")
    ap.add_argument("--copy", default="a", choices=list(staging.SHIFT))
    a = ap.parse_args()
    if not re.fullmatch(r"[\w-]*", a.name) or (a.check not in NAME_IS_OPTIONAL and (a.check == "offline") == bool(a.name)):
        ap.error("NAME: one word, needed by every check except offline, dotnet, pages and web")
    return run(a.commit, a.check, a.name, a.copy)


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
