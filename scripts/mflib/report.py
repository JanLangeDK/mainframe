"""Extract a program's report from job output and compare it with expectations."""
import difflib


def extract(text: str, begin: str, end: str) -> list[str] | None:
    """Lines from the first starting with `begin` through the next starting with `end` (blank lines dropped)."""
    lines = [line.rstrip() for line in text.splitlines()]
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith(begin))
        stop = next(i for i in range(start, len(lines)) if lines[i].startswith(end))
    except StopIteration:
        return None
    return [line for line in lines[start:stop + 1] if line]


def diff(expected: list[str], actual: list[str]) -> list[str]:
    return list(difflib.unified_diff(expected, actual, "expected", "actual", lineterm=""))
