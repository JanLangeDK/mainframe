"""COBOL runtime helpers used by the translated programs: edited PICTUREs, class tests, ROUNDED."""
import re
from decimal import ROUND_HALF_UP, Decimal


def expand(pic: str) -> str:
    return re.sub(r"(.)\((\d+)\)", lambda m: m[1] * int(m[2]), pic)


def edit(value: Decimal, pic: str) -> str:
    """MOVE a number to an edited picture with optional leading sign (- or +), Z suppression, commas, '.', 9."""
    pic = expand(pic)
    sign = pic[0] if pic[0] in "+-" else ""
    body = pic[len(sign):]
    places = len(body) - body.index(".") - 1 if "." in body else 0
    digit_slots = sum(c in "Z9" for c in body)
    units = int(abs(value).scaleb(places).to_integral_value(rounding="ROUND_DOWN")) % 10 ** digit_slots
    digits = iter(str(units).zfill(digit_slots))
    out, significant = [], False
    for c in body:
        if c in "Z9":
            d = next(digits)
            significant |= d != "0" or c == "9"
            out.append(d if significant else " ")
        elif c == ",":
            out.append("," if significant else " ")
        else:  # '.'
            significant = True
            out.append(".")
    lead = {"-": "-" if value < 0 else " ", "+": "-" if value < 0 else "+", "": ""}[sign]
    return lead + "".join(out)


def numeric(text: str) -> bool:
    """Class test NUMERIC on an alphanumeric field."""
    return bool(text) and all("0" <= c <= "9" for c in text)


def rounded(value: Decimal, places: int) -> Decimal:
    """ROUNDED: half away from zero at the receiving field's scale."""
    return value.quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP)


def truncated(value: Decimal, places: int) -> Decimal:
    """Store without ROUNDED: excess decimal places are dropped."""
    return value.quantize(Decimal(1).scaleb(-places), "ROUND_DOWN")
