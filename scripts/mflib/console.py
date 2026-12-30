"""Hercules console access without a network listener: keystrokes via tmux, responses from log/hercules.log.

Hercules runs in tmux session `mvs` (started by ipl.py) with `-o log/hercules.log`.
The tmux socket is private to the user (mode 0700), so nothing is exposed on the network.
"""
import re
import subprocess
import time

from . import config, credentials

STAMP = re.compile(r"^\d\d:\d\d:\d\d ")


class ConsoleUnavailable(OSError):
    pass


def available() -> bool:
    r = subprocess.run([config.TMUX, "has-session", "-t", f"={config.TMUX_SESSION}"], capture_output=True)
    return r.returncode == 0


def send(cmd: str) -> None:
    """Type a Hercules command (prefix '/' for MVS) into the panel and press Enter."""
    if not available():
        raise ConsoleUnavailable(f"tmux session '{config.TMUX_SESSION}' not found (start MVS with scripts/ipl.py)")
    subprocess.run([config.TMUX, "send-keys", "-t", f"={config.TMUX_SESSION}:", "-l", cmd], check=True)
    subprocess.run([config.TMUX, "send-keys", "-t", f"={config.TMUX_SESSION}:", "Enter"], check=True)


def log_size() -> int:
    return config.HERCULES_LOG.stat().st_size if config.HERCULES_LOG.exists() else 0


def lines_since(offset: int) -> list[str]:
    with open(config.HERCULES_LOG, "rb") as fh:
        fh.seek(offset)
        text = credentials.redact(fh.read().decode("latin-1"))
    return [STAMP.sub("", line).rstrip() for line in text.splitlines() if line.strip()]


def command(cmd: str, settle: float = 2.0) -> list[str]:
    """Issue a command and return the log lines written after it (timestamps stripped)."""
    offset = log_size()
    send(cmd)
    time.sleep(settle)
    return lines_since(offset)
