"""Issue a Hercules or MVS operator command via the tmux console channel (no network listener) and print the response.

Usage: uv run scripts/console.py "COMMAND" [--force] [--settle SECS]
       MVS commands start with '/', e.g. "/d a,l". Hercules commands have no prefix, e.g. "devlist 00C".
Only display/query commands are allowed unless --force is given (requires human approval).
Exit:  0 sent | 4 console unreachable | 5 refused (not a query)
"""
import argparse
import re
import sys

from mflib import console

SAFE = re.compile(r"^(/\s*(d\s|\$d).*|devlist\b.*|qd\b.*|qcpuid|qports|qpfkeys|qstor|maxrates|version|shcmdopt|cnslport|uptime|hao\s+list|facility\s+query\b.*)$", re.I)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--settle", type=float, default=2.0)
    a = ap.parse_args()
    if not (SAFE.match(a.command.strip()) or a.force):
        print(f"refused: '{a.command}' is not a display/query command; re-run with --force after human approval",
              file=sys.stderr)
        return 5
    try:
        for line in console.command(a.command.strip(), settle=a.settle):
            print(line)
    except OSError as e:
        print(f"console unreachable: {e}", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
