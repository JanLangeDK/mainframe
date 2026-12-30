"""Copybook record layouts as fixed-length byte records (direct translation of banking/copybooks/*.cpy).

Field kinds: X = alphanumeric, 9 = unsigned zoned decimal (display digits), P = signed packed decimal (COMP-3).
Text is ASCII in this translation; comparisons and sorts of text keys use the EBCDIC collating sequence.
"""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Field:
    offset: int
    length: int
    kind: str           # X, 9, P
    digits: int = 0     # 9 / P: total digits
    scale: int = 0      # 9 / P: digits after the implied decimal point


def X(offset, length):
    return Field(offset, length, "X")


def N(offset, digits, scale=0):
    return Field(offset, digits, "9", digits, scale)


def P(offset, digits, scale=0):
    return Field(offset, digits // 2 + 1, "P", digits, scale)


class Record:
    """A record buffer; fields read and written by COBOL name with MOVE semantics (pad, truncate high-order)."""

    def __init__(self, layout: dict[str, Field], size: int, data: bytes | None = None):
        self.layout, self.size = layout, size
        self.buf = bytearray(data if data is not None else b" " * size)

    def __getitem__(self, name: str):
        f = self.layout[name]
        raw = bytes(self.buf[f.offset:f.offset + f.length])
        if f.kind == "X":
            return raw.decode("ascii")
        if f.kind == "9":
            text = raw.decode("ascii")
            return Decimal(text).scaleb(-f.scale) if text.isdigit() else None  # None: NOT NUMERIC
        return unpack(raw, f.scale)

    def __setitem__(self, name: str, value) -> None:
        f = self.layout[name]
        if f.kind == "X":
            raw = str(value)[:f.length].ljust(f.length).encode("ascii")
        else:
            units = int(Decimal(value).scaleb(f.scale).to_integral_value(rounding="ROUND_DOWN"))
            units = abs(units) % 10 ** f.digits * (-1 if units < 0 and f.kind == "P" else 1)
            raw = str(units).zfill(f.digits).encode("ascii") if f.kind == "9" else pack(units, f.length)
        self.buf[f.offset:f.offset + f.length] = raw

    def spaces(self) -> None:
        self.buf[:] = b" " * self.size

    def raw(self, name: str) -> str:
        """Field as text without numeric interpretation (for class tests and alphanumeric MOVEs)."""
        f = self.layout[name]
        return bytes(self.buf[f.offset:f.offset + f.length]).decode("latin-1")

    def bytes(self) -> bytes:
        return bytes(self.buf)


def pack(units: int, length: int) -> bytes:
    digits = str(abs(units)).zfill(length * 2 - 1)
    nibbles = [int(d) for d in digits] + [0xD if units < 0 else 0xC]
    return bytes(nibbles[i] << 4 | nibbles[i + 1] for i in range(0, len(nibbles), 2))


def unpack(raw: bytes, scale: int) -> Decimal:
    nibbles = [n for b in raw for n in (b >> 4, b & 0xF)]
    if any(n > 9 for n in nibbles[:-1]) or nibbles[-1] not in (0xC, 0xD, 0xF):
        raise Abend("S0C7")  # data exception: invalid packed decimal
    value = int("".join(str(n) for n in nibbles[:-1]))
    return Decimal(-value if nibbles[-1] == 0xD else value).scaleb(-scale)


class Abend(Exception):
    """A program or step ended abnormally; the argument is the system completion code (e.g. SD37)."""


# ---------- banking/copybooks ----------
ACCTREC = {"AC-FLAG": X(0, 1), "AC-NO": X(1, 10), "AC-CUST-ID": X(11, 8), "AC-TYPE": X(19, 1), "AC-STATUS": X(20, 1),
           "AC-BALANCE": P(21, 13, 2), "AC-OD-LIMIT": P(28, 9, 2), "AC-CR-RATE": P(33, 5, 5),
           "AC-OD-RATE": P(36, 5, 5), "AC-ACC-CR": P(39, 15, 6), "AC-ACC-DR": P(47, 15, 6),
           "AC-STMT-OPEN": P(55, 13, 2), "AC-LAST-ACT": X(62, 8), "AC-FEE-DATE": X(70, 8)}
CUSTREC = {"CU-FLAG": X(0, 1), "CU-ID": X(1, 8), "CU-STATUS": X(9, 1), "CU-NAME": X(10, 30),
           "CU-ADDR-1": X(40, 30), "CU-ADDR-2": X(70, 30), "CU-ADDR-3": X(100, 30)}
HISTREC = {"HI-DATE": X(0, 8), "HI-ACCT": X(8, 10), "HI-SEQ": N(18, 6), "HI-TYPE": X(24, 3),
           "HI-AMOUNT": P(27, 11, 2), "HI-BALANCE": P(33, 13, 2), "HI-TRAN-ID": X(40, 12), "HI-TEXT": X(52, 24),
           "HI-LEG": X(76, 1)}
CTLREC = {"CT-JOB": X(0, 8), "CT-DATE": X(8, 8), "CT-COUNT-1": N(16, 7), "CT-COUNT-2": N(23, 7),
          "CT-COUNT-3": N(30, 7), "CT-COUNT-4": N(37, 7), "CT-AMOUNT-1": P(44, 15, 2), "CT-AMOUNT-2": P(52, 15, 2),
          "CT-REMAINDER": P(60, 13, 6)}
SYSCTL = {"SC-LAST-DATE": X(0, 8), "SC-OPEN-DATE": X(8, 8), "SC-STAGE": X(16, 8), "SC-RECON": X(24, 1),
          "SC-STMT": X(25, 1), "SC-EXCEPT": X(26, 1)}
TRANREC = {"TR-ID": X(0, 12), "TR-DATE": X(12, 8), "TR-TYPE": X(20, 3), "TR-ACCT": X(23, 10),
           "TR-TO-ACCT": X(33, 10), "TR-AMOUNT-X": X(43, 11), "TR-AMOUNT": N(43, 11, 2), "TR-CHANNEL": X(54, 2),
           "TR-TEXT": X(56, 24)}
WORKTRN = {"WT-TRAN": X(0, 80), "WT-SEQ": N(80, 6), "WT-DUP": X(86, 1), "WT-REASON": X(87, 3)}
ACCTLOAD = {"AL-NO": X(0, 10), "AL-CUST-ID": X(10, 8), "AL-TYPE": X(18, 1), "AL-STATUS": X(19, 1),
            "AL-BAL-SIGN": X(20, 1), "AL-BALANCE": N(21, 13, 2), "AL-OD-LIMIT": N(34, 9, 2),
            "AL-CR-RATE": N(43, 5, 5), "AL-OD-RATE": N(48, 5, 5), "AL-ACC-CR": N(53, 9, 6),
            "AL-ACC-DR": N(62, 9, 6), "AL-LAST-ACT": X(71, 8)}
CUSTLOAD = {"CL-TYPE": X(0, 1), "CL-ID": X(1, 8), "CL-STATUS": X(9, 1), "CL-NAME": X(10, 30), "CL-LINE": X(9, 1),
            "CL-ADDR": X(10, 30)}
EXPREC = {"EX-ACCT": X(0, 10), "EX-SEQ": N(10, 6), "EX-LEG": X(16, 1), "EX-TYPE": X(17, 3), "EX-AMOUNT": P(20, 11, 2),
          "EX-TRAN-ID": X(26, 12), "EX-REASON": X(38, 3), "EX-ALONE": X(41, 1)}
DETCTL = {"DT-DATE": X(0, 8), "DT-R05": X(8, 1), "DT-R06": X(9, 1), "DT-ACCTS": N(10, 5), "DT-ACCT": X(15, 10),
          "DT-EXPECTED": P(25, 13, 2), "DT-FOUND": P(32, 13, 2), "DT-MOVES": N(39, 5), "DT-KIND": X(44, 8),
          "DT-MOVE-ACCT": X(52, 10), "DT-MOVE-SEQ": N(62, 6), "DT-MOVE-ID": X(68, 12)}
SIZES = {"ACCTREC": 120, "CUSTREC": 200, "HISTREC": 80, "CTLREC": 80, "SYSCTL": 80, "TRANREC": 80, "WORKTRN": 90,
         "ACCTLOAD": 80, "CUSTLOAD": 80, "EXPREC": 80, "DETCTL": 80}
LAYOUTS = {"ACCTREC": ACCTREC, "CUSTREC": CUSTREC, "HISTREC": HISTREC, "CTLREC": CTLREC, "SYSCTL": SYSCTL,
           "TRANREC": TRANREC, "WORKTRN": WORKTRN, "ACCTLOAD": ACCTLOAD, "CUSTLOAD": CUSTLOAD,
           "EXPREC": EXPREC, "DETCTL": DETCTL}


def new(copybook: str, data: bytes | None = None) -> Record:
    return Record(LAYOUTS[copybook], SIZES[copybook], data)
