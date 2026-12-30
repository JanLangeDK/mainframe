"""How an evaluation starts its agent: permissions per task, environment, prompt and command line.

Path rules exist only as Read(...) and Edit(...): Claude Code applies them to Glob, Grep and Write too. ls, cat, grep, git
status and other read-only commands need no rule inside the sandbox and are refused outside it (dontAsk mode).
"""
import json
import os
from pathlib import Path

HOME = Path.home()
BUDGET_USD = "5"
BASH_TIMEOUT_MS = "3000000"  # a full banktest on MVS takes about 10 minutes; Claude Code's default is 2
FILE_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep", "Bash", "TodoWrite"]
READ_ONLY = ["scripts/", "tests/", ".claude/", ".git/", "pyproject.toml", "uv.lock"]  # harness, cases, agent config
OFFLINE = ["uv run scripts/banktest.py --impl *", "uv run scripts/analyse.py *", "uv run scripts/analyse.py",
           "uv run scripts/golden.py status"]
MVS = ["uv run scripts/banktest.py *", "uv run scripts/banktest.py", "uv run scripts/bank.py build *",
       "uv run scripts/bank.py day *", "uv run scripts/compile.py *", "uv run scripts/datasets.py *",
       "uv run scripts/status.py"]
SETTINGS = {"permissions": {"blockReadsOutsideWorkingDirectories": True, "blockWritesOutsideWorkingDirectories": True}}
PASSED_ENV = ("HOME", "USER", "LANG", "TERM")  # USER: the claude.ai login is found through it


def commands(task: dict) -> list[str]:
    """Bash commands the task's agent may run besides read-only ones; MVS tools only for tasks that hold its lock."""
    return OFFLINE + (MVS if task.get("mvs") else []) + task.get("commands", [])


def tools(variant: dict) -> list[str]:
    return FILE_TOOLS + variant["tools"]


def denied(sandbox: Path) -> list[str]:
    """Read-only parts of the sandbox, Claude's own files (transcripts) and everything beside the sandbox."""
    lab = HOME / "mainframe"
    beside = [p for d in (lab, sandbox.parent) if d.is_dir() for p in sorted(d.iterdir())
              if p.is_dir() and not sandbox.is_relative_to(p)]
    return [f"Edit(./{p}**)" if p.endswith("/") else f"Edit(./{p})" for p in READ_ONLY] + \
           [f"Read(/{p}/**)" for p in [HOME / ".claude", *beside]]


def prompt(text: str, task: dict) -> str:
    """The task plus the change rules the harness enforces, the same for every variant."""
    allowed = ", ".join(task["allowed_changes"]) or "none"
    return (f"{text.rstrip()}\n\nRules of this environment: files you may change: {allowed}. Put your own working files "
            f"(test data, notes) in scratch/. {', '.join(READ_ONLY)} are read-only. Stay inside the current "
            "directory. Any other change or access makes the result invalid.\n")


def command(variant: dict, task: dict, model: str, sandbox: Path, text: str) -> list[str]:
    allow = ["Read(./**)", "Edit(./**)", *(f"Bash({c})" for c in commands(task)), *variant["tools"]]
    return ["claude", "-p", text, "--model", model, "--output-format", "stream-json", "--verbose",
            "--no-session-persistence", "--setting-sources", "project", "--strict-mcp-config",
            "--settings", json.dumps(SETTINGS), "--permission-mode", "dontAsk", "--max-budget-usd", BUDGET_USD,
            "--tools", ",".join(tools(variant)), "--allowedTools", ",".join(allow),
            "--disallowedTools", ",".join(denied(sandbox)), "--append-system-prompt", variant["instruction"]]


def base_env(repo: Path) -> dict:
    """Allowlisted environment: no credentials, no session variables, no virtualenv of the main checkout."""
    path = os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if not Path(p).is_relative_to(repo))
    return {k: v for k, v in os.environ.items() if k in PASSED_ENV or k.startswith("MF_")} | {"PATH": path}


def agent_env(env: dict, model: str, sandbox: Path) -> dict:
    """MF_CONFINE makes the lab's tools refuse files outside the sandbox. Subagents run in the foreground on the run's
    model; no auto memory."""
    return env | {"MF_CONFINE": str(sandbox), "CLAUDE_CODE_SUBAGENT_MODEL": model, "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
                  "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
                  "BASH_DEFAULT_TIMEOUT_MS": BASH_TIMEOUT_MS, "BASH_MAX_TIMEOUT_MS": BASH_TIMEOUT_MS}
