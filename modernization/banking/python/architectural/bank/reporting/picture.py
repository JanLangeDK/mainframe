"""COBOL numeric-edited PICTUREs (e.g. -Z,ZZZ,ZZ9.99, +9(11).99, .9(5)) with MOVE semantics: excess integer
digits and decimals are dropped, never rounded."""
import re
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal
from functools import cache


@dataclass(frozen=True)
class Picture:
    sign: str        # '', '-' or '+'
    body: str        # expanded: Z 9 , .

    @property
    def places(self) -> int:
        return len(self.body) - self.body.index(".") - 1 if "." in self.body else 0

    @property
    def slots(self) -> int:
        return sum(c in "Z9" for c in self.body)

    def format(self, value: Decimal) -> str:
        units = int(abs(value).scaleb(self.places).to_integral_value(ROUND_DOWN)) % 10 ** self.slots
        digits = iter(str(units).zfill(self.slots))
        out, significant = [], False
        for c in self.body:
            if c in "Z9":
                d = next(digits)
                significant |= d != "0" or c == "9"
                out.append(d if significant else " ")
            elif c == ",":
                out.append("," if significant else " ")
            else:
                significant = True
                out.append(".")
        return self.sign_char(value) + "".join(out)

    def sign_char(self, value: Decimal) -> str:
        if not self.sign:
            return ""
        if value < 0:
            return "-"
        return " " if self.sign == "-" else "+"


@cache
def picture(spec: str) -> Picture:
    body = re.sub(r"(.)\((\d+)\)", lambda m: m[1] * int(m[2]), spec)
    sign = body[0] if body[0] in "+-" else ""
    return Picture(sign, body[len(sign):])


def edit(value: Decimal, spec: str) -> str:
    return picture(spec).format(value)
