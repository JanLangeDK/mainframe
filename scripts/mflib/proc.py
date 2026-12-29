"""Run a command in its own session with a timeout that really ends it."""
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path


def kill_session(sid: int) -> None:
    """SIGKILL every process of the session, including children that moved to their own process group."""
    for pid in map(int, subprocess.run(["ps", "-axo", "pid="], capture_output=True, text=True).stdout.split()):
        try:
            if os.getsid(pid) == sid:
                os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass  # ended meanwhile, or not ours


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
            kill_session(p.pid)
            p.wait()
            rc = "timeout"
        out.seek(0), err.seek(0)
        return {"rc": rc, "seconds": round(time.perf_counter() - start, 3), "stdout": out.read(), "stderr": err.read()}
