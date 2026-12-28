"""Exclusive lock serialising use of shared mainframe resources (reader, printer)."""
import fcntl
import time
from contextlib import contextmanager

from . import config


class LockTimeout(Exception):
    pass


@contextmanager
def mainframe_lock(timeout: float = 300):
    config.RESULTS.mkdir(exist_ok=True)
    with open(config.LOCK_FILE, "w") as fh:
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise LockTimeout(f"mainframe lock busy > {timeout}s: {config.LOCK_FILE}")
                time.sleep(1)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
