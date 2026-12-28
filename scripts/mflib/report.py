"""Compare a captured report (exact class-Z dataset) with expectations."""
import difflib


def lines(text: str) -> list[str]:
    """Report lines; trailing blanks are not observable (the Hercules printer trims them)."""
    return [line.rstrip() for line in text.splitlines()]


def diff(expected: list[str], actual: list[str]) -> list[str]:
    return list(difflib.unified_diff(expected, actual, "expected", "actual", lineterm=""))
