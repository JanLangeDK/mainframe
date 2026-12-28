"""Mainframe health: Hercules process, local ports, exposed listeners, MVS activity.

Usage: uv run scripts/status.py [--no-mvs]
Exit:  0 healthy | 1 Hercules up but MVS not responding | 4 Hercules down
"""
import argparse
import socket
import subprocess
import sys

from mflib import config, console

PORTS = {"TSO 3270": config.TSO_PORT, "ASCII reader": config.READER_PORT, "Hercules HTTP": config.HTTP_PORT}


def hercules_pids() -> list[int]:
    out = subprocess.run(["pgrep", "-f", f"{config.HERCULES_BIN} .*tk5.cnf"], capture_output=True, text=True)
    return [int(p) for p in out.stdout.split()]


def port_open(port: int) -> bool:
    try:
        socket.create_connection((config.HOST, port), timeout=2).close()
        return True
    except OSError:
        return False


def exposed_listeners(pid: int) -> list[str]:
    """TCP listeners of `pid` not bound to loopback."""
    out = subprocess.run(["lsof", "-nP", "-a", "-p", str(pid), "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True)
    names = [line.split()[-2] for line in out.stdout.splitlines()[1:]]
    return [n for n in names if not n.startswith(("127.0.0.1:", "[::1]:", "localhost:"))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-mvs", action="store_true", help="skip MVS console query")
    a = ap.parse_args()
    pids = hercules_pids()
    print(f"Hercules: {'running pid ' + ','.join(map(str, pids)) if pids else 'NOT RUNNING'}")
    if not pids:
        return 4
    for label, port in PORTS.items():
        print(f"  {label:<14} 127.0.0.1:{port:<5} {'open' if port_open(port) else 'CLOSED'}")
    exposed = exposed_listeners(pids[0])
    if exposed:
        print(f"  WARNING: {len(exposed)} listeners on non-loopback addresses: {' '.join(exposed[:8])}"
              f"{' ...' if len(exposed) > 8 else ''}")
    if a.no_mvs:
        return 0
    try:
        lines = console.command("/d a,l")
    except OSError as e:
        print(f"MVS: console unreachable ({e})")
        return 1
    if not any("IEE102I" in line for line in lines):
        print("MVS: no response to D A,L (not IPLed or console busy)")
        return 1
    print("MVS: responding")
    for line in lines[1:]:
        print("  " + line.lstrip("/").strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
