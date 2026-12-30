"""Correlate a submission with its JES2 job number and collect its printed output.

PRINTER1 (class A, prt/prt00e.txt): job log, JCL, messages, listings, SYSOUT=*.
PRINTER2 (class Z, prt/prt00f.txt): the job's single report DD (SYSOUT=Z), captured exactly.
Both printers frame each job with separator pages: '****<class>  START  JOB  n  NAME' ... '****<class>   END   JOB  n  NAME'.
"""
import re
import time
from dataclasses import dataclass
from pathlib import Path

from . import config


@dataclass
class Job:
    name: str
    number: int
    text: str
    report: str | None = None


def normalize(raw: bytes) -> str:
    """Printer bytes -> text lines: page breaks (\\r\\f, \\f) and overprint (\\r) become newlines."""
    text = raw.decode("ascii", errors="replace")
    return text.replace("\r\f", "\n").replace("\f", "\n").replace("\r", "\n")


def size(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def read_from(path: Path, offset: int) -> bytes:
    """Bytes after `offset`; whole file if it was truncated (a new IPL recreates printer files)."""
    if size(path) < offset:
        offset = 0
    with open(path, "rb") as fh:
        fh.seek(offset)
        return fh.read()


def _sep(kind: str, cls: str, name: str, number: int | None) -> re.Pattern:
    num = str(number) if number is not None else r"(\d+)"
    return re.compile(rf"^\*\*\*\*{cls}\s+{kind}\s+JOB\s+{num}\s+{re.escape(name)}\s.*$", re.M)


def find_job(text: str, name: str, number: int | None = None) -> Job | None:
    """Complete PRINTER1 output of job `name` (number `number`, or the first one found)."""
    start = _sep("START", "A", name, number).search(text)
    if not start:
        return None
    number = number if number is not None else int(start.group(1))
    ends = list(_sep("END", "A", name, number).finditer(text, start.start()))
    return Job(name, number, text[start.start():ends[-1].end()] + "\n") if ends else None


def find_report(raw: bytes, name: str, number: int, cls: str = "Z") -> str | None:
    """Exact text of the job's class-`cls` dataset: after the last START separator line, before the END page."""
    text = raw.decode("ascii", errors="replace").replace("\r\f", "\f")
    starts = list(_sep("START", cls, name, number).finditer(text))
    end = _sep("END", cls, name, number).search(text, starts[-1].end()) if starts else None
    if not end:
        return None
    body = text[starts[-1].end():end.start()]
    ff = body.rfind("\f")
    if ff < 0:
        return None  # END separator page must start with a form feed
    body = body[:ff]
    body = body[1:] if body.startswith("\n") else body  # newline ending the START separator line
    return body.replace("\f", "")  # remaining form feeds are page ejects, not data


READER = r"JOB\s+(\d+)\s+\$HASP100 {name}\s+ON READER[12]\b"


def wait_for_number(name: str, offset: int, timeout: float) -> int | None:
    """JES2 job number from '$HASP100 NAME ON READERn' in the hardcopy log after `offset`."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if number := find_number(name, offset):
            return number
        time.sleep(1)
    return None


def find_number(name: str, offset: int) -> int | None:
    m = re.search(READER.format(name=re.escape(name)), read_from(config.HARDCOPY, offset).decode("latin-1"))
    return int(m[1]) if m else None


def wait_for(fetch, timeout: float):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = fetch()
        if result is not None:
            time.sleep(1)  # let trailing separator lines flush, then read again
            return fetch()
        time.sleep(2)
    return None


def wait_for_job(name: str, number: int, offset: int, timeout: float) -> Job | None:
    return wait_for(lambda: find_job(normalize(read_from(config.PRINTER1, offset)), name, number), timeout)


def wait_for_report(name: str, number: int, offset: int, timeout: float) -> str | None:
    return wait_for(lambda: find_report(read_from(config.PRINTER2, offset), name, number), timeout)
