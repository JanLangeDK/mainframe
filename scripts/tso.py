"""Scripted TSO session via s3270: probe the logon screen, or log on, run commands, log off.

Usage: uv run scripts/tso.py probe                      connect, show USS logon screen, disconnect (no login)
       uv run scripts/tso.py run "CMD" ["CMD" ...]     log on, run TSO commands at READY, log off
Credentials: MF_TSO_USER (default HERC02); password only from the macOS login Keychain,
             generic password item service "mainframe-lab-tso", account = user (see docs/RUNBOOK.md):
             security add-generic-password -U -s mainframe-lab-tso -a HERC02 -w   (prompts; nothing in history)
The password is passed to s3270 over a pipe only; it is never printed, logged or put in argv/env.
Exit:  0 ok | 2 logon/command failure | 3 timeout | 4 unreachable | 5 no credentials
"""
import argparse
import os
import sys

from mflib import credentials, jobs
from mflib.terminal import S3270, TerminalError

USER = os.environ.get("MF_TSO_USER", "HERC02").upper()
MORE = "***"
ISPF = "ISPF primary option menu"  # HERC02's logon proc ISPLOGON starts ISPF; X exits to READY


def to_ready(t: S3270, timeout: float = 60, ask_again: bool = False) -> str:
    """Press Enter through '***' prompts and exit ISPF until READY. ask_again: one Enter when nothing known appears."""
    expected = ["READY", MORE, "IKJ56", "INVALID", ISPF]
    for _ in range(20):
        try:
            hit, screen = t.wait_for(expected, timeout)
        except TerminalError:  # seen once: TSO was at READY, but the terminal never got that line; Enter makes TSO write it again
            if not ask_again:
                raise
            print("note: no READY line after the logon, asking for it again", file=sys.stderr)
            t.type_enter()
            hit, screen = t.wait_for(expected, timeout)
        if hit == "READY":
            return screen
        if hit == ISPF:
            t.type_enter("X")
            continue
        if hit == "INVALID":
            raise TerminalError(f"logon rejected:\n{screen}")
        if hit == "IKJ56" and MORE not in screen:
            raise TerminalError(f"TSO message:\n{screen}")
        t.type_enter()
    raise TerminalError("never reached READY")


def logon(t: S3270, pw: str, user: str = USER) -> str:
    t.connect()
    t.type_enter(user)
    t.wait_for(["PASSWORD"], 30)
    t.type_enter(pw)
    return to_ready(t, 30, ask_again=True)


def logoff(t: S3270) -> None:
    t.do("Clear()")
    t.type_enter("LOGOFF")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["probe", "run"])
    ap.add_argument("commands", nargs="*")
    a = ap.parse_args()
    pw = None
    if a.action == "run":
        pw = credentials.password(USER)
        if not pw:
            print(f"no Keychain password for {USER} (service {credentials.SERVICE}); see --help", file=sys.stderr)
            return jobs.USAGE
    try:
        t = S3270()
    except OSError as e:
        print(f"s3270 unavailable: {e}", file=sys.stderr)
        return jobs.INFRA
    try:
        if a.action == "probe":
            print(t.connect())
            return jobs.OK
        print(logon(t, pw))
        for cmd in a.commands:
            t.do("Clear()")
            t.type_enter(cmd)
            print(f"--- {cmd}\n{to_ready(t)}")
        logoff(t)
        return jobs.OK
    except TerminalError as e:
        print(f"TSO failure: {e}", file=sys.stderr)
        return jobs.TIMEOUT if "timeout" in str(e) else jobs.FAILED
    finally:
        t.close()


if __name__ == "__main__":
    sys.exit(main())
