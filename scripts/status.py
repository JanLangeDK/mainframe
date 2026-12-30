"""Mainframe health: Hercules process, console channel, local ports, listener exposure, MVS activity.

Usage: uv run scripts/status.py [--no-mvs]
Exit:  0 healthy | 1 Hercules up but MVS/console not responding | 2 listener on a non-loopback address, or not verifiable | 4 Hercules down
"""
import argparse
import socket
import subprocess
import sys
from pathlib import Path

from mflib import config, console, inflight

PORTS = {"TSO 3270": config.TSO_PORT, "ASCII reader": config.READER_PORT}
LOOPBACK = ("127.0.0.1:", "[::1]:", "localhost:", "udp:127.0.0.1:", "udp:[::1]:")


class AuditError(OSError):
    """The listeners could not be inspected: this is not proof that nothing is exposed."""


def hercules_pids() -> list[int]:
    """Hercules processes of this installation, however started. One whose directory is unknown counts as ours."""
    r = subprocess.run(["pgrep", "-x", "hercules"], capture_output=True, text=True)
    if r.returncode > 1:  # 1: no such process
        raise AuditError(f"pgrep exit {r.returncode}: {r.stderr.strip()}")
    return [int(pid) for pid in r.stdout.split() if working_directory(pid) in (None, config.MVS_HOME.resolve())]


def working_directory(pid: str) -> Path | None:
    try:
        out = subprocess.run(["lsof", "-a", "-p", pid, "-d", "cwd", "-Fn"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    return next((Path(line[1:]) for line in out.splitlines() if line.startswith("n/")), None)


def port_open(port: int) -> bool:
    try:
        socket.create_connection((config.HOST, port), timeout=2).close()
        return True
    except OSError:
        return False


def listeners(pid: int) -> list[str]:
    """TCP listeners and bound UDP sockets of `pid`."""
    tcp = sockets(pid, "-iTCP", "-sTCP:LISTEN")
    missing = [port for port in PORTS.values() if not any(name.endswith(f":{port}") for name in tcp)]
    if missing:
        raise AuditError(f"lsof does not show port {missing}, which this MVS must have open")
    return tcp + [f"udp:{name}" for name in sockets(pid, "-iUDP")]


def sockets(pid: int, *select: str) -> list[str]:
    """Socket names from lsof. No socket found is exit 1 with no output at all; anything unclear raises AuditError."""
    try:
        r = subprocess.run(["lsof", "-nP", "-Fn", "-a", "-p", str(pid), *select], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise AuditError(f"lsof did not run: {e}") from e
    fields = r.stdout.splitlines()
    if r.stderr.strip() or r.returncode > 1 or (r.returncode == 1) != (not fields):
        raise AuditError(f"lsof exit {r.returncode}: {r.stderr.strip() or 'unexpected output'}")
    names = [f[1:] for f in fields if f.startswith("n")]
    if len(names) != sum(f.startswith("f") for f in fields) or not all(":" in n for n in names):
        raise AuditError("lsof output not understood")
    return names


def mvs_activity() -> list[str] | None:
    lines = console.command("/d a,l")
    return lines if any("IEE102I" in line for line in lines) else None


def report_mvs() -> bool:
    """Print the MVS activity; False if the console or MVS does not respond."""
    try:
        lines = mvs_activity()
    except OSError as e:
        print(f"MVS: console unavailable ({e})")
        return False
    if lines is None:
        print("MVS: no response to D A,L")
        return False
    print("MVS: responding")
    for line in lines[1:]:
        print("  " + line.lstrip("/").strip())
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-mvs", action="store_true", help="skip MVS console query")
    a = ap.parse_args()
    try:
        pids = hercules_pids()
    except AuditError as e:
        print(f"Hercules: UNKNOWN, {e}")
        return 2
    print(f"Hercules: {'running pid ' + ','.join(map(str, pids)) if pids else 'NOT RUNNING'}")
    if not pids:
        return 4
    print(f"  console channel: tmux session '{config.TMUX_SESSION}' {'present' if console.available() else 'MISSING'}")
    for label, port in PORTS.items():
        print(f"  {label:<14} 127.0.0.1:{port:<5} {'open' if port_open(port) else 'CLOSED'}")
    try:
        names = [n for p in pids for n in listeners(p)]
        bad = [n for n in names if not n.startswith(LOOPBACK)]
        print(f"  listeners: {len(names)} total, {len(bad)} on non-loopback addresses")
    except AuditError as e:
        bad = [f"UNKNOWN, audit failed: {e}"]
    for name in bad:
        print(f"  EXPOSED: {name}")
    if record := inflight.load():
        print(f"JOB WITH UNKNOWN OUTCOME: {record['job']} ({record['started']}); submissions are refused: uv run scripts/inflight.py")
    responding = a.no_mvs or report_mvs()
    if bad:
        return 2
    return 0 if responding else 1


if __name__ == "__main__":
    sys.exit(main())
