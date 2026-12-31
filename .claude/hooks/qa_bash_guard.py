"""PreToolUse guard for the QA agent: read-only commands, and scripts/qarun.py to run anything.

Reads the hook JSON on stdin; exit 2 (with reason on stderr) blocks the command. Everything is refused that is not named here. The shell may do nothing
but start the named commands: no variables, substitution, redirection, background, comments, braces or escapes, except inside single quotes.
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

READERS = {"cat", "head", "tail", "grep", "ls", "wc", "diff", "cmp", "shasum", "cut", "stat", "pwd", "echo", "od", "sort", "uniq", "sed", "find", "git"}
GIT = {"status", "log", "diff", "show", "ls-files", "merge-base", "rev-parse"}
ADDRESS = r"(\d+|\$|/[^/\\\[\n]*/)"  # no escape or [: sed and this pattern could disagree where the address ends
PRINT = re.compile(rf"{ADDRESS}(,{ADDRESS})?p(;{ADDRESS}(,{ADDRESS})?p)*")
FIND = {"-name", "-iname", "-path", "-ipath", "-type", "-newer", "-maxdepth", "-mindepth", "-size", "-mmin", "-mtime", "-empty", "-not", "-o", "-a", "-print", "-print0"}
GREP = re.compile(r"-[abcEFhHiIlLnoPqrRsvwxABCm0-9]*e?")
SORT = re.compile(r"-[bdfghinrsuV]*(k[\d.,bdfginr]*|t.?)?")
GREP_LONG = ("--include=", "--exclude=", "--exclude-dir=")
IN_EVALUATION = "MF_CONFINE" in os.environ  # set by scripts/mflib/evalagent.py for a run in its own copy of the repository
WORD = re.compile(r"[\w./^~-]+")


class Refused(Exception):
    pass


def commands(line: str) -> list[list[str]]:
    """The commands of a line, each as its words; Refused when the shell would do more than start them."""
    parts, quote, skip = [""], "", False
    for here, after in zip(line, line[1:] + " "):
        if skip:
            skip = False
            continue
        if quote:
            if here == quote:
                quote = ""
            elif quote == '"' and here in "$`\\":
                raise Refused(f"{here} inside double quotes; use single quotes")
        elif here in "'\"":
            quote = here
        elif here in "|;\n" or here == after == "&":
            skip = here == after
            parts.append("")
            continue
        elif here in "&$`\\<>(){}#\r":
            raise Refused(f"the shell character {here!r} outside single quotes")
        parts[-1] += here
    if quote:
        raise Refused("unbalanced quotes")
    return [words for words in map(shlex.split, parts) if words]


def script_ok(words: list[str]) -> bool:
    """uv run [-q] and one of four scripts of this repository; in the sandbox of an evaluation run also the tests of the .NET bank, which qarun.py cannot run there."""
    words = [w for w in words[2:] if w != "-q"]
    if not all(WORD.fullmatch(w) for w in words):
        return False
    if IN_EVALUATION and words[:1] in (["scripts/equivalence.py"], ["scripts/webtest.py"]):
        return words[0] == "scripts/webtest.py" or words[1:3] in (["--impl", "dotnet"], ["--impl", "web"])
    match words:
        case ["scripts/qarun.py", commit, _, *rest]:
            return not commit.startswith("-") and all(not w.startswith("-") or w == "--copy" for w in rest)
        case ["scripts/status.py"] | ["scripts/release.py", "verify"]:
            return True
        case ["scripts/release.py", "verify", name]:
            return not name.startswith("-")
        case ["scripts/spool.py", *_]:
            return True
    return False


def tree_ok(folder: list[str]) -> bool:
    """A folder for git -C. Not under results: git obeys the settings of a repository, and a check could have put one there."""
    return bool(folder) and bool(WORD.fullmatch(folder[0])) and "results" not in f"{folder[0]}/{Path(folder[0]).expanduser().resolve()}".lower()


def reader_ok(words: list[str]) -> bool:
    """The options with which a reading command would write a file or start another program."""
    name, args = words[0], words[1:]
    options = [a for a in args if a.startswith("-")]
    match name:
        case "sort":
            return all(SORT.fullmatch(o) for o in options)
        case "uniq":
            return all(re.fullmatch(r"-[cdiu]+", a) for a in args)  # a second name, also from *, would be written
        case "sed":
            return len(args) >= 2 and options == ["-n"] and args[0] == "-n" and bool(PRINT.fullmatch(args[1]))
        case "find":
            return set(options) <= FIND  # not a list of bad ones: the find of the Bash tool knows more than Apple's
        case "grep":
            return all(GREP.fullmatch(o) or o.startswith(GREP_LONG) for o in options)
        case "git":
            rest = args[2:] if args[:1] == ["-C"] else args
            return (rest is args or tree_ok(args[1:2])) and bool(rest) and rest[0] in GIT and not any(o.startswith(("--ou", "--ext", "--textconv")) for o in options)
    return name in READERS


def check(line: str) -> str | None:
    try:
        for words in commands(re.sub(r"(?<=\s)2>(&1|/dev/null)(?=\s|$)", "", line)):
            if not (script_ok(words) if words[:2] == ["uv", "run"] else reader_ok(words)):
                return f"QA may only read, and run programs through scripts/qarun.py; blocked: {' '.join(words)[:80]}"
    except Refused as reason:
        return f"not allowed for QA: {reason}"
    return None


def main() -> int:
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    reason = check(command)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
