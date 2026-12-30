"""Start native ARM64 Hercules + IPL MVS 3.8j in detached tmux session `mvs`, logging to log/hercules.log.

Usage: uv run scripts/ipl.py [--timeout SECS]
       Panel: tmux attach -t mvs   (detach: Ctrl-b d — do not type 'quit' or exit the panel)
Same environment as mvs_arm64 (sources local_conf/tk5.parm, HERCULES_RC=scripts/ipl.rc), plus -o log/hercules.log.
Refuses if Hercules is already running. Waits for MVS 'system initialization complete'.
Exit:  0 IPL complete | 3 timeout | 4 failed to start | 5 already running
"""
import argparse
import shlex
import subprocess
import sys
import time

from mflib import config, jobs
from status import hercules_pids

READY = "system initialization complete"


def launch_command() -> str:
    home = shlex.quote(str(config.MVS_HOME))
    return (f"cd {home} && export PATH=/opt/homebrew/bin:$PATH && unset DYLD_LIBRARY_PATH DYLD_FALLBACK_LIBRARY_PATH"
            " && { [ -f local_conf/tk5.parm ] && . local_conf/tk5.parm; true; }"
            " && { [ -f log/hercules.log ] && mv log/hercules.log log/hercules.prev.log; true; }"
            f" && export HERCULES_RC=scripts/ipl.rc && exec {config.HERCULES_BIN} -f conf/tk5.cnf -o {shlex.quote(str(config.HERCULES_LOG))}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args()
    if hercules_pids():
        print("Hercules already running; not starting a second instance", file=sys.stderr)
        return jobs.USAGE
    started = time.time()
    r = subprocess.run([config.TMUX, "new-session", "-d", "-s", config.TMUX_SESSION, "-x", "160", "-y", "50",
                        "/bin/bash", "-c", launch_command()], capture_output=True, text=True)
    if r.returncode:
        print(f"tmux failed: {r.stderr.strip()}", file=sys.stderr)
        return jobs.INFRA
    print(f"started in tmux session '{config.TMUX_SESSION}'; waiting for IPL (up to {a.timeout:.0f}s)")
    while time.time() - started < a.timeout:
        time.sleep(5)
        if not hercules_pids():
            print("Hercules exited during startup; see log/hercules.log", file=sys.stderr)
            return jobs.INFRA
        hc = config.HARDCOPY
        if hc.exists() and hc.stat().st_mtime >= started and READY in hc.read_text(errors="replace"):
            print(f"MVS IPL complete after {time.time() - started:.0f}s")
            return jobs.OK
    print("timeout waiting for MVS initialization", file=sys.stderr)
    return jobs.TIMEOUT


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
