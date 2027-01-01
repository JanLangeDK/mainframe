"""Run a command in its own session with a timeout that really ends it."""
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path


def family(root: int) -> set[int]:
    """The process, its descendants and every process in a session one of them started."""
    lines = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines()
    parents, found = dict(map(int, line.split()) for line in lines), {root}
    while new := {p for p, parent in parents.items() if p not in found and (parent in found or session(p) in found)}:
        found |= new
    return found


def session(pid: int) -> int | None:
    try:
        return os.getsid(pid)
    except (ProcessLookupError, PermissionError):
        return None  # ended meanwhile, or not ours


def kill_family(root: int) -> None:
    for pid in family(root):
        try:
            os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass  # ended meanwhile, or not ours


def kill_inside(folder: Path) -> int:
    """Ends every process that works inside the folder, also one that left its parents behind; returns how many there were."""
    listed = subprocess.run(["lsof", "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fpn"], capture_output=True, text=True).stdout
    if not listed:
        raise RuntimeError("lsof lists no process: cannot tell what is still running in " + str(folder))
    found, pid = set(), 0
    for line in listed.splitlines():
        if line[0] == "p":
            pid = int(line[1:])
        elif line[0] == "n" and Path(line[1:]).is_relative_to(folder.resolve()):
            found.add(pid)
    for pid in found - {os.getpid()}:
        kill_family(pid)
    return len(found - {os.getpid()})


def timed(cmd: list[str], cwd: Path, env: dict | None = None, timeout: float | None = None) -> dict:
    """{rc, seconds, stdout, stderr}; rc is "timeout" or "not-found" when there is no exit code. Output goes to files:
    a surviving grandchild that holds a pipe open cannot block the harness."""
    start = time.perf_counter()
    with tempfile.TemporaryFile("w+", errors="replace") as out, tempfile.TemporaryFile("w+", errors="replace") as err:
        try:
            p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                 start_new_session=True)
        except FileNotFoundError as e:
            return {"rc": "not-found", "seconds": 0.0, "stdout": "", "stderr": str(e)}
        try:
            rc = p.wait(timeout)
        except subprocess.TimeoutExpired:
            kill_family(p.pid)
            p.wait()
            rc = "timeout"
        out.seek(0), err.seek(0)
        return {"rc": rc, "seconds": round(time.perf_counter() - start, 3), "stdout": out.read(), "stderr": err.read()}
