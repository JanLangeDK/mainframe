"""Exclusive lock serialising use of shared mainframe resources (reader, printer)."""
import fcntl
import os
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


@contextmanager
def experiment_guard(timeout: float = 7200):
    """Whole MVS session of a tool (banktest, bank.py, compile, ...): waits while an evaluation experiment uses the
    mainframe and keeps new experiments out meanwhile. Inside an experiment (MF_EXPERIMENT set by the harness, which
    holds the lock) it does nothing."""
    if os.environ.get("MF_EXPERIMENT"):
        yield
        return
    with mainframe_lock(timeout=timeout, path=config.EXPERIMENT_LOCK):
        yield
