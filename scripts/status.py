"""Mainframe health: Hercules process, console channel, local ports, listener exposure, MVS activity.

Usage: uv run scripts/status.py [--no-mvs]
Exit:  0 healthy | 1 Hercules up but MVS/console not responding | 2 listener on a non-loopback address | 4 Hercules down
"""
import argparse
import re
import socket
import subprocess
import sys

from mflib import config, console

PORTS = {"TSO 3270": config.TSO_PORT, "ASCII reader": config.READER_PORT}
LOOPBACK = ("127.0.0.1:", "[::1]:", "localhost:", "udp:127.0.0.1:", "udp:[::1]:")


def hercules_pids() -> list[int]:
    """Hercules of this installation: ipl.py names its log file on the command line (a staging copy has another one)."""
    pattern = f"^{config.HERCULES_BIN} .*tk5.cnf -o {re.escape(str(config.HERCULES_LOG))}$"
    out = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return [int(p) for p in out.stdout.split()]


def port_open(port: int) -> bool:
    try:
        socket.create_connection((config.HOST, port), timeout=2).close()
        return True
    except OSError:
        return False


def listeners(pid: int) -> list[str]:
    """TCP listeners and bound UDP sockets of `pid`."""
    tcp = subprocess.run(["lsof", "-nP", "-a", "-p", str(pid), "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True)
    udp = subprocess.run(["lsof", "-nP", "-a", "-p", str(pid), "-iUDP"], capture_output=True, text=True)
    return ([line.split()[-2] for line in tcp.stdout.splitlines()[1:]]
            + [f"udp:{line.split()[-1]}" for line in udp.stdout.splitlines()[1:]])


def exposed(pid: int) -> list[str]:
    return [n for n in listeners(pid) if not n.startswith(LOOPBACK)]


def mvs_activity() -> list[str] | None:
    lines = console.command("/d a,l")
    return lines if any("IEE102I" in line for line in lines) else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-mvs", action="store_true", help="skip MVS console query")
    a = ap.parse_args()
    pids = hercules_pids()
    print(f"Hercules: {'running pid ' + ','.join(map(str, pids)) if pids else 'NOT RUNNING'}")
    if not pids:
        return 4
    print(f"  console channel: tmux session '{config.TMUX_SESSION}' {'present' if console.available() else 'MISSING'}")
    for label, port in PORTS.items():
        print(f"  {label:<14} 127.0.0.1:{port:<5} {'open' if port_open(port) else 'CLOSED'}")
    all_listeners = [n for p in pids for n in listeners(p)]
    bad = [n for p in pids for n in exposed(p)]
    print(f"  listeners: {len(all_listeners)} total, {len(bad)} on non-loopback addresses")
    for name in bad:
        print(f"  EXPOSED: {name}")
    if not a.no_mvs:
        try:
            lines = mvs_activity()
        except OSError as e:
            print(f"MVS: console unavailable ({e})")
            return 1
        if lines is None:
            print("MVS: no response to D A,L")
            return 1
        print("MVS: responding")
        for line in lines[1:]:
            print("  " + line.lstrip("/").strip())
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
