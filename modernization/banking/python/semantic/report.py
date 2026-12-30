"""Report text in the legacy layouts (printer lines, trailing blanks dropped)."""
from decimal import Decimal


def text(value: str, width: int) -> str:
    return value[:width].ljust(width)


def count(n: int) -> str:
    """Z,ZZZ,ZZ9"""
    return f"{n:>9,}"


def signed(value: Decimal, width: int, places: int = 2) -> str:
    """Leading-minus edited amount, e.g. -Z,ZZZ,ZZZ,ZZZ,ZZ9.99 (blank sign when not negative)."""
    return ("-" if value < 0 else " ") + f"{abs(value):>{width - 1},.{places}f}"


def plus(value: Decimal, digits: int, places: int) -> str:
    """+9(n).9(m): explicit sign, zero-filled."""
    return ("-" if value < 0 else "+") + f"{abs(value):0{digits + places + 1}.{places}f}"


def zero_filled(value: Decimal, digits: int, places: int) -> str:
    return f"{abs(value):0{digits + places + 1}.{places}f}"


def rate(value: Decimal) -> str:
    """.9(5)"""
    return f"{abs(value):.5f}"[1:]


def line(*parts: str) -> str:
    return "".join(parts).rstrip()


def labelled_count(label: str, n: int) -> str:
    return line(text(label, 20), count(n))


def error_count(label: str, n: int) -> str:
    """ZZ,ZZ9 after a 30-column label"""
    return line(text(label, 30), f"{n:>6,}")


def labelled_amount(label: str, value: Decimal) -> str:
    return line(text(label, 20), signed(value, 21))


def labelled_remainder(label: str, value: Decimal) -> str:
    return line(text(label, 20), signed(value, 17, 6))


def check(label: str, ok: bool) -> str:
    return line(text(label, 30), "PASS" if ok else "FAIL")
