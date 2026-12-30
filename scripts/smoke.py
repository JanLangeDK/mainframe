"""Demonstration in the real c3270 program (docs/online/DEMO.md), typed into a hidden tmux window as a person would.

Usage: uv run scripts/smoke.py              log on, start the application, look up account 1001, end, log off (changes nothing)
       uv run scripts/smoke.py --transfer   on fresh test data (resets HERC02.OBANK.*): inquiry, transfer 100.50, pending, batch day
                                            20261202, balances again. Use a staging copy: scripts/staging.py run smoke.py --transfer
Evidence: results/smoke/<time>.txt. Exit: 0 every screen as expected | 2 not
"""
import argparse
import subprocess
import sys
import time
from collections.abc import Callable

import obank
from mflib import config, credentials, jobs, lock

USER = "HERC02"
DAY = "20261202"


class Terminal:
    """c3270 in its own tmux server, so that the console session of MVS cannot be hit."""

    def __init__(self, pages: list[str]) -> None:
        self.tmux = [config.TMUX, "-L", f"smoke-{config.TSO_PORT}"]
        self.pages = pages  # evidence, shared by all parts of one run

    def __enter__(self) -> "Terminal":
        self.do("new-session", "-d", "-s", "d", "-x", "82", "-y", "46",
                f"TERM=xterm-256color c3270 {config.HOST}:{config.TSO_PORT}")
        return self

    def __exit__(self, *_: object) -> None:
        subprocess.run([*self.tmux, "kill-session", "-t", "d"], capture_output=True)

    def do(self, *args: str, **options: str) -> str:
        return subprocess.run([*self.tmux, *args], check=True, capture_output=True, text=True, **options).stdout

    def screen(self) -> str:
        return credentials.redact(self.do("capture-pane", "-p", "-t", "d"))

    def expect(self, *texts: str) -> None:
        """Wait until every text is on the screen; keep the page as evidence."""
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            page = self.screen()
            if all(text in page for text in texts):
                self.pages.append("\n".join(line for line in page.splitlines() if line.strip()))
                return
            time.sleep(0.3)
        raise RuntimeError(f"expected {texts}, screen:\n{self.screen()}")

    def key(self, name: str) -> None:
        deadline = time.monotonic() + 60
        while "X Wait" in (page := self.screen()) or "X SYSTEM" in page:
            if time.monotonic() > deadline:
                raise RuntimeError(f"keyboard stays locked, screen:\n{page}")
            time.sleep(0.2)
        self.do("send-keys", "-t", "d", name)
        time.sleep(1)

    def type(self, *fields: str) -> None:
        """Type the fields (account fields skip on when full, others need Tab), then Enter."""
        time.sleep(0.7)
        for i, text in enumerate(fields):
            self.do("send-keys", "-t", "d", "-l", text)
            time.sleep(0.3)
            if i < len(fields) - 1 and len(text) < 10:
                self.key("Tab")
        self.key("Enter")

    def password(self) -> None:
        secret = credentials.password(USER)
        if not secret:
            raise RuntimeError(f"no Keychain password for {USER}")
        self.do("load-buffer", "-b", "p", "-", input=secret)
        self.do("paste-buffer", "-d", "-b", "p", "-t", "d")
        self.key("Enter")


def start(t: Terminal) -> None:
    time.sleep(2)
    if "Logon ===>" not in t.screen():  # the logo stays until Clear (Ctrl-A, c)
        t.key("C-a")
        t.key("c")
    t.expect("Logon ===>")
    t.type(USER)
    t.expect("PASSWORD")
    t.password()
    for _ in range(12):
        page = t.screen()
        if "ISPF primary option" in page:
            t.type("X")
        elif "READY" in page:
            break
        else:
            t.key("Enter")
    t.expect("READY")
    t.type(f"EXEC '{obank.CLIST}(OBANK)'")
    t.expect("MAIN MENU")


def inquiry(t: Terminal, account: str, *expected: str) -> None:
    t.type("1")
    t.expect("OBMINQ")
    t.type(account)
    t.expect(*expected)
    t.key("F3")
    t.expect("MAIN MENU")


def end(t: Terminal) -> None:
    t.key("F3")
    t.expect("READY")
    t.type("LOGOFF")
    t.expect("Logon ===>")


def look(t: Terminal) -> None:
    start(t)
    inquiry(t, "0000001001", "CUSTOMER . . . . .  0", "BALANCE")
    end(t)


def transfer(t: Terminal) -> None:
    start(t)
    inquiry(t, "0000001001", "1,500.00")
    t.type("2")
    t.expect("TRANSFER REQUEST")
    t.type("0000001001", "0000001002", "100.50", "SMOKE TEST")
    t.expect("RECORDED. THE NEXT BATCH DAY POSTS IT")
    t.key("F3")
    t.expect("MAIN MENU")
    inquiry(t, "0000001001", "1,500.00", "100.50", "PENDING")
    end(t)


def posted(t: Terminal) -> None:
    start(t)
    inquiry(t, "0000001001", "1,399.50", "POSTED")
    inquiry(t, "0000001002", "25,100.50", "POSTED")
    end(t)


def run_parts(parts: list[Callable[[Terminal], None]], pages: list[str]) -> int:
    """Each part in a new terminal; the batch day runs after the transfer."""
    for part in parts:
        with Terminal(pages) as t:
            part(t)
        if part is transfer and obank.day(DAY, False):
            return jobs.FAILED
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transfer", action="store_true")
    ap.add_argument("--confirm", action="store_true", help="allow --transfer to reset the data of the normal MVS")
    a = ap.parse_args()
    if a.transfer and (code := obank.reset(obank.BASE / "accounts.txt", a.confirm)):
        return code
    out = config.RESULTS / "smoke" / f"{time.strftime('%Y%m%d-%H%M%S')}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    pages: list[str] = []
    try:
        code = run_parts([transfer, posted] if a.transfer else [look], pages)
    except (RuntimeError, subprocess.CalledProcessError) as e:
        print(f"FAIL {e}", file=sys.stderr)
        code = jobs.FAILED
    finally:
        out.write_text(("\n" + "-" * 80 + "\n").join(pages) + "\n")
    if code == jobs.OK:
        print(f"PASS {len(pages)} screens as expected  evidence: {out}")
    return code


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
