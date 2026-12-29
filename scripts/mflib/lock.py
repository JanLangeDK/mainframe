"""Exclusive lock serialising use of shared mainframe resources (reader, printer)."""
import fcntl
import time
from contextlib import contextmanager
from pathlib import Path

from . import config


class LockTimeout(Exception):
    pass


@contextmanager
def mainframe_lock(timeout: float = 300, path: Path | None = None):
    path = path or config.LOCK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise LockTimeout(f"lock busy > {timeout}s: {path}")
                time.sleep(1)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
