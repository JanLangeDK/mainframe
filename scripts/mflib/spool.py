"""Locate a job's output in the PRINTER1 file by its JES2 separator pages."""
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


def normalize(raw: bytes) -> str:
    """Printer bytes -> text lines: page breaks (\\r\\f, \\f) and overprint (\\r) become newlines."""
    text = raw.decode("ascii", errors="replace")
    return text.replace("\r\f", "\n").replace("\f", "\n").replace("\r", "\n")


def _start(name: str) -> re.Pattern:
    return re.compile(rf"^\*\*\*\*A\s+START\s+JOB\s+(\d+)\s+{re.escape(name)}\s", re.M)


def _end(name: str, number: int) -> re.Pattern:
    return re.compile(rf"^\*\*\*\*A\s+END\s+JOB\s+{number}\s+{re.escape(name)}\s.*$", re.M)


def find_job(text: str, name: str) -> Job | None:
    """Return the first complete job named `name` in `text`, else None."""
    start = _start(name).search(text)
    if not start:
        return None
    number = int(start.group(1))
    ends = list(_end(name, number).finditer(text, start.start()))
    if not ends:
        return None
    return Job(name, number, text[start.start():ends[-1].end()] + "\n")


def size(path: Path = config.PRINTER1) -> int:
    return path.stat().st_size


def wait_for_job(name: str, offset: int, timeout: float, path: Path = config.PRINTER1) -> Job | None:
    """Poll the printer file (from byte `offset`) until the job's END separator appears."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with open(path, "rb") as fh:
            fh.seek(offset)
            job = find_job(normalize(fh.read()), name)
        if job:
            time.sleep(1)  # let the trailing separator lines flush
            with open(path, "rb") as fh:
                fh.seek(offset)
                return find_job(normalize(fh.read()), name)
        time.sleep(2)
    return None
