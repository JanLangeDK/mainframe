"""Printer reports: fixed-width lines in the legacy layouts, trailing blanks dropped."""
from decimal import Decimal

from .picture import edit

COUNT = "Z,ZZZ,ZZ9"
AMOUNT = "-Z,ZZZ,ZZZ,ZZZ,ZZ9.99"
REMAINDER = "-Z,ZZZ,ZZ9.999999"


def pad(text: str, width: int) -> str:
    return text[:width].ljust(width)


class Report:
    def __init__(self):
        self.lines: list[str] = []

    def line(self, *parts: str) -> "Report":
        self.lines.append("".join(parts).rstrip())
        return self

    def count(self, label: str, n: int, width: int = 20) -> "Report":
        return self.line(pad(label, width), edit(Decimal(n), COUNT))

    def amount(self, label: str, value: Decimal) -> "Report":
        return self.line(pad(label, 20), edit(value, AMOUNT))

    def remainder(self, label: str, value: Decimal) -> "Report":
        return self.line(pad(label, 20), edit(value, REMAINDER))

    def check(self, label: str, passed: bool) -> "Report":
        return self.line(pad(label, 30), "PASS" if passed else "FAIL")
