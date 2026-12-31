"""The box a discovery session runs in: the real Claude Code program, able to read one folder of source and to reach one local port. Nothing else.

Two walls, tested apart (scripts/blind.py probe):
1. Claude Code itself: only the tool Read, only inside the current folder, no settings, memory, skills or servers of the user.
2. The macOS sandbox around the whole process and its children: no file of any user, no other program, no other port, no Keychain.
"""
import json
import os
import subprocess
from pathlib import Path

SANDBOX = "/usr/bin/sandbox-exec"
CLAUDE = Path("~/.local/bin/claude").expanduser()
TOOLS = ["Read"]  # Claude Code offers no search tool of its own in this mode; the export has a list of its files
CLOSED = ("/Users", "/Volumes", "/private/tmp", "/private/var/folders", "/private/var/root", "/private/var/db", "/Library/Keychains", "/opt", "/usr/local")
SERVICES = "".join(f'(global-name "com.apple.{n}")' for n in ("system.opendirectoryd.libinfo", "system.logger", "system.notification_center"))
SETTINGS = {"permissions": {"blockReadsOutsideWorkingDirectories": True, "blockWritesOutsideWorkingDirectories": True}}


def profile(readable: list[Path], writable: list[Path], programs: list[Path] | None, port: int) -> str:
    """`programs`: all that may be started; None (only for the probe) lets anything start, so that the walls behind it are tested too."""
    names = lambda kind, paths: " ".join(f'({kind} "{p}")' for p in paths)  # noqa: E731
    open_ = [p.resolve() for p in (*readable, *writable)]
    started = [p.resolve() for p in programs or []]
    parents = sorted({a for p in (*open_, *started) for a in p.parents})
    only = f"(deny process-exec*)(allow process-exec* {names('literal', started)})(deny process-fork)" if programs else ""
    return (f"(version 1)(allow default)(deny file-read* {names('subpath', CLOSED)})(allow file-read-metadata {names('literal', parents)})"
            f"(allow file-read* {names('subpath', open_)} {names('literal', started)})"
            f"(deny file-write*)(allow file-write* {names('subpath', [p.resolve() for p in writable])} (literal \"/dev/null\") (literal \"/dev/tty\"))"
            f"(deny network*)(allow network-outbound (remote ip \"localhost:{port}\")){only}"
            f"(deny job-creation)(deny signal)(allow signal (target same-sandbox))(deny process-info* (target others))(deny lsopen)(deny appleevent-send)(deny mach-lookup)(allow mach-lookup {SERVICES})")


def environment(home: Path, port: int) -> dict:
    """Nothing of the user's environment: no names, keys, or paths."""
    return {"HOME": str(home), "TMPDIR": str(home), "CLAUDE_CONFIG_DIR": str(home / "config"), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8", "TERM": "dumb",
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}", "ANTHROPIC_API_KEY": "none-local-control", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_TMPDIR": str(home), "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def session(source: Path, home: Path, port: int, prompt: str, model: str, timeout: int = 120) -> subprocess.CompletedProcess:
    """One fresh headless Claude Code session on `source`; its answers come from whatever listens on `port`."""
    claude = CLAUDE.resolve()
    command = [str(claude), "--bare", "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--strict-mcp-config",
               "--setting-sources", "", "--settings", json.dumps(SETTINGS), "--permission-mode", "dontAsk", "--tools", ",".join(TOOLS), "--allowedTools", "Read(./**)"]
    return boxed(command, source, home, port, [claude], timeout)


def boxed(command: list[str], source: Path, home: Path, port: int, programs: list[Path] | None, timeout: int = 60) -> subprocess.CompletedProcess:
    home.mkdir(parents=True, exist_ok=True)
    return subprocess.run([SANDBOX, "-p", profile([source], [home], programs, port), *command], cwd=source, env=environment(home, port), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=timeout, errors="replace")
