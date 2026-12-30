"""Minimal s3270 driver: send actions, read screens, wait for text."""
import subprocess
import time

from . import config, credentials

# Input typed immediately after NETSOL draws the logon screen is lost ~20% of the time (7/34 runs:
# field ignored or INPUT NOT RECOGNIZED); with 0.5 s: 0/20 raw + 0/20 via tso.py (+0/20 soak, results/tso/).
# Fixed delay, not a handshake: may need raising if NETSOL is slow under load. See docs/JOURNAL.md 2026-12-29.
USS_SETTLE = 0.5


class TerminalError(Exception):
    pass


class S3270:
    def __init__(self):
        self.proc = subprocess.Popen(["/opt/homebrew/bin/s3270"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def do(self, action: str) -> list[str]:
        self.proc.stdin.write(action + "\n")
        self.proc.stdin.flush()
        data = []
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise TerminalError(f"s3270 exited during {action.split('(')[0]}")
            line = line.rstrip("\n")
            if line == "ok":
                return data
            if line == "error":
                raise TerminalError(f"{action.split('(')[0]} failed: {' '.join(data[-2:])}")
            if line.startswith("data: "):
                data.append(line[6:])

    def screen(self) -> str:
        return credentials.redact("\n".join(self.do("Ascii()")))

    def wait_for(self, texts: list[str], timeout: float) -> tuple[str, str]:
        """Poll the screen until one of `texts` appears; return (text, screen)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            s = self.screen()
            for t in texts:
                if t in s:
                    return t, s
            time.sleep(0.5)
        raise TerminalError(f"timeout waiting for {texts}; last screen:\n{s}")

    def connect(self, timeout: float = 30) -> str:
        self.do(f"Connect({config.HOST}:{config.TSO_PORT})")
        self.do("Wait(10,Output)")
        self.do("Reset()")
        self.do("Clear()")  # attention: VTAM then writes the USS logon screen
        screen = self.wait_for(["Logon ===>"], timeout)[1]
        time.sleep(USS_SETTLE)
        return screen

    def type_enter(self, text: str = "") -> None:
        self.do("Wait(10,Unlock)")
        if text:
            escaped = text.replace("\\", "\\\\").replace('"', '\\"')
            self.do(f'String("{escaped}")')  # errors report only the action name, never its argument
        self.do("Enter()")

    def connected(self) -> bool:
        return self.do("Query(ConnectionState)")[0] != "not-connected"

    def close(self) -> None:
        try:
            self.do("Disconnect()")
            self.do("Quit()")
        except TerminalError:
            pass
        self.proc.wait(timeout=10)
