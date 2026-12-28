"""Hercules console access through the local HTTP server (port 8038)."""
import html
import re
import time
import urllib.parse
import urllib.request

from . import config

TAG = re.compile(r"<[^>]+>")


def _url(command: str | None, msgcount: int) -> str:
    q = {"msgcount": msgcount}
    if command:
        q |= {"command": command, "send": "Send"}
    return f"http://{config.HOST}:{config.HTTP_PORT}/cgi-bin/tasks/syslog?{urllib.parse.urlencode(q)}"


def syslog(command: str | None = None, msgcount: int = 200, timeout: float = 5) -> list[str]:
    """Return the Hercules log lines (after optionally issuing a command)."""
    with urllib.request.urlopen(_url(command, msgcount), timeout=timeout) as r:
        page = r.read().decode("latin-1")
    body = page.split("Hercules System Log", 1)[-1].split("Command:", 1)[0]
    return [html.unescape(line).rstrip() for line in TAG.sub("", body).splitlines() if line.strip()]


def http_up() -> bool:
    try:
        syslog(msgcount=1, timeout=3)
        return True
    except OSError:
        return False


def command(cmd: str, settle: float = 2.0, msgcount: int = 300) -> list[str]:
    """Issue a Hercules command (prefix '/' for MVS) and return the lines logged after its echo."""
    syslog(cmd, msgcount=1)
    time.sleep(settle)
    lines = syslog(msgcount=msgcount)
    echo = [i for i, line in enumerate(lines) if line.endswith(cmd) or line.endswith(cmd.lstrip("/"))]
    return lines[echo[-1]:] if echo else lines[-20:]
