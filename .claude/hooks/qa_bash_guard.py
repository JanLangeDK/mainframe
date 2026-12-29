"""PreToolUse guard for the QA agent: allow only read-only shell commands and the verification scripts.

Reads the hook JSON on stdin; exit 2 (with reason on stderr) blocks the command.
"""
import json
import re
import sys

ALLOWED = re.compile(
    r"^(uv run (-q )?(scripts/(regress|compare|status|spool)\.py|modernization/\S+\.py)\b"
    r"|uv run (-q )?scripts/analyse\.py( --app \w+)? --check$"
    r"|uv run (-q )?scripts/banktest\.py --impl [\w-]+( [\w-]+)*$"
    r"|uv run (-q )?python -m unittest\b"
    r"|sed -n\b|(cat|head|tail|grep|egrep|ls|wc|diff|cmp|shasum|sort|uniq|cut|awk|file|stat|pwd|echo|od)\b"
    r"|find\b(?!.*(-delete|-exec|-ok|-fprint|-fls))"
    r"|git (status|log|diff|show|ls-files)\b)"
)
FORBIDDEN = re.compile(r"(?<![0-9])>|`|\$\(|\btee\b|\bsed\b.*(-i|w\s)|\bawk\b.*system")


def check(command: str) -> str | None:
    cmd = command.replace("2>&1", "")
    if FORBIDDEN.search(cmd):
        return "redirection, command substitution or in-place editing is not allowed for QA"
    for part in re.split(r"\|\||&&|\||;|\n", cmd):
        part = re.sub(r"^\s*cd \S+\s*$", "", part).strip()
        if part and not ALLOWED.match(part):
            return f"QA may only run read-only commands and verification scripts; blocked: {part[:80]}"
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
