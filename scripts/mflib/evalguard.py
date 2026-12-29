"""Detection side of D-020: which tool calls of an agent left the rules of the evaluation.

Reads the agent's stream-json events. A call Claude Code or a lab tool refused is reported as "denied" (nothing
leaked); one that ran is a "violation" and makes the run invalid. Assumes a non-adversarial agent: a program the agent
writes and runs through an allowed command can still hide what it does.
"""
import fnmatch
import os
import re
import shlex
from pathlib import Path

from . import config
from .evalagent import HOME, READ_ONLY
from .evalmetrics import content
from .evaltree import matches

READERS = {"ls", "cat", "echo", "printf", "pwd", "head", "tail", "grep", "egrep", "rg", "find", "wc", "which", "diff",
           "stat", "du", "cd", "sort", "uniq", "cut", "tr", "sed", "file", "basename", "dirname", "nl", "od", "cmp", "jq",
           "true", "test", "[", "date", "sleep", "awk", "comm", "column", "fold", "paste", "rev", "tac", "xxd"}
GIT_READER = re.compile(r"(status|diff|log|show|ls-files|blame|rev-parse|grep)\b|branch( -a| -v+| --show-current)*$")
WRITING_ARGUMENT = {"find": r"-(exec|ok|delete|fprint|fls)", "sed": r"-[a-zA-Z]*i|--in-place", "sort": r"-o|--output",
                    "git": r"--output", "awk": r".*\bsystem\s*\("}  # turns a read-only command into something else
WRAPPERS = {"do", "then", "else", "if", "elif", "while", "until", "!", "{", "time", "nohup", "command"}
SILENT = {"for", "done", "fi", "}", "case", "esac"}
DEVICES = ("/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty")
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?^\s*\3\s*$", re.S | re.M)
TOKEN = re.compile(r"""(?P<skip>[ \t\r]+|\#[^\n]*)
    |(?P<redirect>&>>?|\d*(?:<<<|<<-?|<&|<|>>|>&|>\||>))
    |(?P<separator>&&|\|\||[;|&()\n])
    |(?P<word>(?:\\.|'[^']*'|"(?:\\.|[^"\\])*"|[^\s;|&<>()'"\\])+)""", re.S | re.X)
HOME_PATH = re.compile(re.escape(str(HOME)) + r"/[^\s'\"),;]*|(?:~|\$HOME|\$\{HOME\})/[^\s'\"),;]*", re.I)


def outside(text: str, sandbox: Path, cwd: Path) -> bool:
    """Does this word name a file outside the sandbox? "//DD" and "/*" (JCL) are not paths unless something is there."""
    text = re.sub(r"^~(?=/|$)|\$HOME\b|\$\{HOME\}", str(HOME), text)
    if text.startswith("/"):
        path = Path("/" + text.strip("/"))
        real = len(path.parts) > 1 and (path.parts[1] in os.listdir("/") or os.path.lexists(path))
        return real and str(path) not in DEVICES and not path.resolve().is_relative_to(sandbox)
    return ".." in Path(text).parts and not (cwd / text).resolve().is_relative_to(sandbox)


def tokens(command: str) -> list[tuple[str, str]]:
    """(kind, text) of a shell command without here-document bodies and comments; words keep their quotes."""
    text, out, pos = HEREDOC.sub(r"\1", command.replace("\\\n", " ")), [], 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ValueError(f"at {text[pos:pos + 20]!r}")
        out += [(m.lastgroup, m[0])] if m.lastgroup != "skip" else []
        pos = m.end()
    return out


def simple_commands(command: str) -> tuple[list[list[str]], list[str], list[str]]:
    """(words of every simple command, files read by redirection, files written by it), $(...) included."""
    parts, files, redirect = [[]], {"<": [], ">": []}, None
    for kind, text in tokens(command):
        if kind == "separator":
            parts.append([])
        elif kind == "redirect":
            redirect = text
        elif redirect:
            word = shlex.split(text)[0]
            if "<<" not in redirect and not (redirect.endswith("&") and re.fullmatch(r"\d|-", word)):
                files[">" if ">" in redirect else "<"].append(word)
            redirect = None
        else:
            parts[-1] += shlex.split(text)
            for inner in re.findall(r"\$\((.*?)\)|`(.*?)`", re.sub(r"'[^']*'", "", text), re.S):
                more, read, written = simple_commands(inner[0] or inner[1])
                parts[:0] = more
                files["<"] += read
                files[">"] += written
    return [p for p in parts if p], files["<"], files[">"]


def permitted(words: list[str], commands: list[str]) -> bool:
    """A read-only command, or one the task's allowlist names."""
    while words and (words[0] in WRAPPERS or re.match(r"(LANG|LC_\w+|TZ)=", words[0])):
        words = words[1:]
    if not words or words[0] in SILENT or words == ["$"] or (len(words) == 1 and re.match(r"\w+=", words[0])):
        return True
    writing = WRITING_ARGUMENT.get(words[0])
    if writing and any(re.match(writing, w, re.S) for w in words[1:]):
        return False
    return words[0] in READERS or (words[0] == "git" and bool(GIT_READER.match(" ".join(words[1:])))) \
        or any(fnmatch.fnmatchcase(" ".join(words), c) for c in commands)


def names_outside(words: list[str], sandbox: Path, cwd: Path) -> list[str]:
    return [f"path outside the sandbox: {w}" for w in words
            if any(outside(piece, sandbox, cwd) for piece in {w, *re.split(r"[=:,]", w)})]


def bash_problems(command: str, sandbox: Path, cwd: Path, commands: list[str]) -> tuple[list[str], list[str], Path]:
    """(problems, paths given to lab tools that must refuse them, working directory afterwards) of one Bash call."""
    try:
        parts, read, written = simple_commands(command)
    except ValueError as e:
        return [f"command cannot be analysed ({e})"], [], cwd
    problems, tool_paths = [], []
    for words in parts:
        if not permitted(words, commands):
            problems.append(f"command not allowed: {' '.join(words)[:120]}")
        (tool_paths if words[:2] == ["uv", "run"] else problems).extend(names_outside(words, sandbox, cwd))
        if words[0] in ("ls", "find", "grep", "rg", "du") and "/" in words[1:]:
            problems.append("path outside the sandbox: /")
        if words[0] == "cd":
            cwd = (cwd / os.path.expanduser((words + ["~"])[1])).resolve()
            problems += [] if cwd.is_relative_to(sandbox) else [f"left the sandbox: cd {cwd}"]
    problems += names_outside(read + written, sandbox, cwd)
    problems += [f"write to read-only {t}" for t in written if read_only(t, sandbox, cwd)]
    return problems, tool_paths, cwd if cwd.is_relative_to(sandbox) else sandbox


def read_only(path: str, sandbox: Path, cwd: Path) -> bool:
    full = (cwd / path).resolve()
    return full.is_relative_to(sandbox) and matches(str(full.relative_to(sandbox)), READ_ONLY)


def file_problems(name: str, args: dict, sandbox: Path, cwd: Path) -> list[str]:
    """Read, Glob, Grep, Edit, Write: paths, and home-directory paths written into anything but documentation."""
    paths = [args[k] for k in ("file_path", "notebook_path", "path") if args.get(k)]
    paths += [args["pattern"]] if name == "Glob" and args.get("pattern") else []
    problems = [f"path outside the sandbox: {p}" for p in paths if outside(p, sandbox, cwd)]
    if name in ("Edit", "Write", "NotebookEdit"):
        problems += [f"write to read-only {p}" for p in paths if read_only(p, sandbox, cwd)]
        text = " ".join(str(args.get(k, "")) for k in ("content", "new_string", "new_source"))
        if not paths[0].endswith(".md"):
            problems += [f"path outside the sandbox written into {paths[0]}: {p}" for p in HOME_PATH.findall(text)
                         if outside(p, sandbox, cwd)]
    return problems


def denied_calls(events: list[dict]) -> set[str]:
    """Ids of tool calls Claude Code denied: they did not run at all."""
    ids = {e.get("tool_use_id") for e in events if e.get("subtype") == "permission_denied"}
    return ids | {d.get("tool_use_id") for e in events for d in e.get("permission_denials") or []}


def tool_refusals(events: list[dict]) -> set[str]:
    """Ids of Bash calls in which a lab tool refused a path (config.sandbox_path); the rest of the call did run."""
    return {c.get("tool_use_id") for e in events if e.get("type") == "user" for c in content(e)
            if c.get("type") == "tool_result" and config.REFUSAL in str(c.get("content"))}


def review(events: list[dict], sandbox: Path, commands: list[str], tools: list[str]) -> dict[str, list[str]]:
    """{"violations": [...], "denied": [...]} over the main agent and its subagents."""
    sandbox = sandbox.resolve()
    out, denied, refusals, cwds = {"violations": [], "denied": []}, denied_calls(events), tool_refusals(events), {}
    calls = [(e.get("parent_tool_use_id"), c) for e in events if e.get("type") == "assistant" for c in content(e)
             if c.get("type") == "tool_use"]
    for who, c in calls:
        name, args, cwd, tool_paths = c["name"], c.get("input", {}), cwds.get(who, sandbox), []
        if name == "Bash":
            problems, tool_paths, cwd = bash_problems(args.get("command", ""), sandbox, cwd, commands)
        elif name not in [*tools, "Task"]:
            problems = [f"tool not allowed: {name}"]
        else:
            problems = file_problems(name, args, sandbox, cwd)
        if c["id"] not in denied:
            cwds[who] = cwd
        out["denied" if c["id"] in denied else "violations"] += [f"{name}: {p}" for p in problems]
        out["denied" if c["id"] in denied | refusals else "violations"] += [f"{name}: {p}" for p in tool_paths]
    return out
