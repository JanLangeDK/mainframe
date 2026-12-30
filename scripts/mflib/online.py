"""Drive a KICKS session through s3270: TSO logon, KICKS start and stop, transactions, map fields, screen evidence."""
import itertools
import time
from pathlib import Path

import tso
from . import config, credentials
from .terminal import S3270, TerminalError

SETTLE = 0.3
NUMBERS = itertools.count(1)  # of the saved screens, shared by all sessions of a run


class Session:
    """One terminal: `with Session("HERC02") as s:` logs on, and on leaving ends KICKS and logs off.
    A dropped line leaves the TSO session waiting on MVS: `Session(reconnect=True)` continues it on its last screen."""

    def __init__(self, user: str = "HERC02", evidence: Path | None = None, reconnect: bool = False):
        self.user, self.evidence, self.reconnect = user, evidence, reconnect
        self.t = S3270()

    def __enter__(self):
        password = credentials.password(self.user)
        if not password:
            raise TerminalError(f"no Keychain password for {self.user}")
        try:
            if self.reconnect:
                self._resume(password)
            else:
                tso.logon(self.t, password, self.user)
        except Exception:
            self.t.close()
            raise
        return self

    def __exit__(self, *_):
        try:
            if self.t.connected() and not self.at_ready():
                self.stop_kicks()
            if self.t.connected():
                self.t.type_enter("LOGOFF")  # no Clear first: TSO ignores it just after a full-screen program
                time.sleep(2)
        finally:
            self.t.close()

    def _resume(self, password: str) -> None:
        self.t.connect()
        self.t.type_enter(f"{self.user} RECONNECT")
        self.t.wait_for(["PASSWORD"], 30)
        self.t.type_enter(password)
        hit, _ = self.t.wait_for(["RECONNECT SUCCESSFUL", "KSGM for", "F3="], 30)  # the message or the redrawn screen
        if hit == "RECONNECT SUCCESSFUL":
            self.key("Enter()")

    def drop_line(self) -> None:
        """Disconnect as a broken network would: no logoff, KICKS keeps running."""
        self.t.do("Disconnect()")

    def screen(self) -> str:
        return self.t.screen()

    def key(self, action: str) -> str:
        """Press a key ("Enter()", "PF(3)", "Clear()") and return the screen once the keyboard is free again."""
        self.t.do(action)
        self.t.do("Wait(30,Unlock)")
        time.sleep(SETTLE)
        return self.screen()

    def fill(self, *values: str) -> None:
        """Type into the unprotected fields in screen order; "" leaves a field unchanged."""
        for i, value in enumerate(values):
            if value:
                self.t.do("Home()")  # not a Tab from the last field: a full field skips on by itself
                for _ in range(i):
                    self.t.do("Tab()")
                self.t.do("EraseEOF()")
                self.t.do(f'String("{value}")')

    def at_ready(self) -> bool:
        """TSO READY on a line of its own (the application also shows the word ALREADY)."""
        return any(line.strip() == "READY" for line in self.screen().splitlines())

    def snap(self, name: str) -> str:
        """Save the current screen as evidence and return it."""
        screen = self.screen()
        if self.evidence:
            self.evidence.mkdir(parents=True, exist_ok=True)
            (self.evidence / f"{next(NUMBERS):03}-{self.user}-{name}.txt").write_text(screen + "\n")
        return screen

    def ready_command(self, command: str) -> str:
        self.t.do("Clear()")
        self.t.type_enter(command)
        return tso.to_ready(self.t)

    def start_kicks(self, clist: str, first_screen: str) -> str:
        """Start KICKS from READY and wait for the screen of its first transaction."""
        self.t.do("Clear()")
        self.t.type_enter(f"EXEC '{clist}'")
        for _ in range(5):
            hit, screen = self.t.wait_for([first_screen, tso.MORE], 60)
            if hit == first_screen:
                time.sleep(SETTLE)
                return self.snap("kicks-started")
            self.snap("kicks-startup")
            self.t.type_enter()
            time.sleep(1)
        raise TerminalError(f"KICKS did not start:\n{screen}")

    def transaction(self, tranid: str) -> str:
        self.t.do("Wait(10,Unlock)")
        self.t.do(f'String("{tranid}")')
        return self.key("Enter()")

    def leave_application(self) -> None:
        """PF3 out of the maps (not out of the menu: that ends KICKS), then Clear until the screen is blank (KICKS objects to Clear on a blank screen)."""
        self.t.do("Reset()")  # typing into a protected field locks the keyboard
        for _ in range(8):
            screen = self.screen()
            if not screen.strip():
                return
            self.key("PF(3)" if "F3=" in screen and "F3=END" not in screen else "Clear()")
        raise TerminalError(f"cannot leave the application:\n{screen}")

    def stop_kicks(self) -> str:
        """PF3 out of every map; an application that ends on a blank screen needs KSSF as well."""
        self.t.do("Reset()")
        while "F3=" in self.screen():
            self.key("PF(3)")
        if not self.at_ready():
            self.leave_application()
            self.transaction("KSSF")
        return tso.to_ready(self.t)
