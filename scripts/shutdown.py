"""Graceful MVS shutdown + Hercules power-off using TK5's own scripts/shutdown sequence.

Sent through the tmux console channel (scripts/ipl.py). Sequence (TK5): F BSPPILOT,SHUTNOW -> $PJES2 -> Z EOD -> QUIESCE -> stopall/sysclear/quit.
Usage: uv run scripts/shutdown.py --confirm [--allow-tso-users] [--timeout SECS]
Never kills the process: on timeout it reports and leaves Hercules running for a human to inspect.
Exit:  0 Hercules exited cleanly | 3 timeout | 4 not running / console unreachable | 5 refused
"""
import argparse
import re
import sys
import time

from mflib import console, inflight, jobs, lock
from status import hercules_pids

USER_LINE = re.compile(r"^/?\s+([A-Z0-9#@$]{1,7})\s+\S*$")


def tso_users() -> list[str]:
    lines = console.command("/d ts,l")
    return [m.group(1) for line in lines if (m := USER_LINE.match(line))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--confirm", action="store_true", help="required: human approved this shutdown")
    ap.add_argument("--allow-tso-users", action="store_true")
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args()
    if not a.confirm:
        print("refused: shutdown is disruptive; re-run with --confirm after human approval", file=sys.stderr)
        return jobs.USAGE
    if record := inflight.load():
        print(f"refused: the outcome of {record['job']} is not known, and its output is lost at the next start. "
              "First: uv run scripts/inflight.py", file=sys.stderr)
        return jobs.USAGE
    pids = hercules_pids()
    if not pids:
        print("Hercules not running", file=sys.stderr)
        return jobs.INFRA
    try:
        users = tso_users()
        if users and not a.allow_tso_users:
            print(f"refused: TSO users logged on: {', '.join(users)} (log off, or pass --allow-tso-users)",
                  file=sys.stderr)
            return jobs.USAGE
        with lock.mainframe_lock(timeout=60):
            console.send("script scripts/shutdown")
    except (OSError, lock.LockTimeout) as e:
        print(f"console unreachable: {e}", file=sys.stderr)
        return jobs.INFRA
    print(f"shutdown initiated; waiting up to {a.timeout:.0f}s for Hercules pid {pids[0]} to exit")
    deadline = time.monotonic() + a.timeout
    while time.monotonic() < deadline:
        time.sleep(5)
        if not hercules_pids():
            print("Hercules exited: shutdown complete")
            return jobs.OK
    print("timeout: Hercules still running. NOT killed. Inspect the panel / log/hardcopy.log", file=sys.stderr)
    return jobs.TIMEOUT


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
