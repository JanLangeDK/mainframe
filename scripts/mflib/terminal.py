"""Minimal s3270 driver: send actions, read screens, wait for text."""
import queue
import subprocess
import threading
import time

from . import config, credentials

# Input typed immediately after NETSOL draws the logon screen is lost ~20% of the time (7/34 runs:
# field ignored or INPUT NOT RECOGNIZED); with 0.5 s: 0/20 raw + 0/20 via tso.py (+0/20 soak, results/tso/).
# Fixed delay, not a handshake: may need raising if NETSOL is slow under load. See docs/JOURNAL.md 2026-12-29.
USS_SETTLE = 0.5
ACTION_TIMEOUT = 60  # seconds for one s3270 action; the longest wait we ask for is Wait(30,Unlock)


class TerminalError(Exception):
    pass


class S3270:
    def __init__(self):
        self.proc = subprocess.Popen(["/opt/homebrew/bin/s3270"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.lines: queue.Queue[str] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        """Pass on what s3270 writes; '' at the end. A thread, because a pipe cannot be read with a time limit."""
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put("")

    def do(self, action: str) -> list[str]:
        self.proc.stdin.write(action + "\n")
        self.proc.stdin.flush()
        name, data, deadline = action.split("(")[0], [], time.monotonic() + ACTION_TIMEOUT
        while True:
            try:
                line = self.lines.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                self.proc.kill()  # our own s3270, not Hercules; the TSO session stays and can be reconnected
                raise TerminalError(f"timeout: s3270 did not finish {name} within {ACTION_TIMEOUT} s") from None
            if not line:
                self.lines.put("")  # later actions see the end too
                raise TerminalError(f"s3270 exited during {name}")
            line = line.rstrip("\n")
            if line == "ok":
                return data
            if line == "error":
                raise TerminalError(f"{name} failed: {' '.join(data[-2:])}")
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
            self.do("Quit()")  # also closes the connection
        except (TerminalError, BrokenPipeError):
            self.proc.kill()
        self.proc.wait(timeout=10)
