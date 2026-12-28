"""Start Hercules + IPL MVS in a detached tmux session using the verified launcher (mvs_arm64).

Usage: uv run scripts/ipl.py [--timeout SECS]
       Attach to the Hercules panel later with:  tmux attach -t mvs   (detach: Ctrl-b d)
Refuses to start if Hercules is already running. Waits for the MVS 'system initialization complete' message.
Exit:  0 IPL complete | 3 timeout | 4 failed to start | 5 already running
"""
import argparse
import subprocess
import sys
import time

from mflib import config, jobs
from status import hercules_pids

SESSION = "mvs"
READY = "system initialization complete"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args()
    if hercules_pids():
        print("Hercules already running; not starting a second instance", file=sys.stderr)
        return jobs.USAGE
    started = time.time()
    r = subprocess.run(["/opt/homebrew/bin/tmux", "new-session", "-d", "-s", SESSION, "-c", str(config.MVS_HOME),
                        str(config.MVS_HOME / "mvs_arm64")], capture_output=True, text=True)
    if r.returncode:
        print(f"tmux failed: {r.stderr.strip()}", file=sys.stderr)
        return jobs.INFRA
    print(f"started in tmux session '{SESSION}'; waiting for IPL (up to {a.timeout:.0f}s)")
    while time.time() - started < a.timeout:
        time.sleep(5)
        if not hercules_pids():
            print("Hercules exited during startup; check: tmux attach -t mvs / log/", file=sys.stderr)
            return jobs.INFRA
        hc = config.HARDCOPY
        if hc.exists() and hc.stat().st_mtime >= started and READY in hc.read_text(errors="replace"):
            print(f"MVS IPL complete after {time.time() - started:.0f}s")
            return jobs.OK
    print("timeout waiting for MVS initialization", file=sys.stderr)
    return jobs.TIMEOUT


if __name__ == "__main__":
    sys.exit(main())
