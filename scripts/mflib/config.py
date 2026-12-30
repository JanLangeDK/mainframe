"""Paths and ports for the local TK5 installation (override via environment)."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MVS_HOME = Path(os.environ.get("MF_HOME", Path.home() / "mainframe/tk5/mvs-tk5"))
HOST = "127.0.0.1"
PORTS = {"MF_TSO_PORT": 3270, "MF_READER_PORT": 3505, "MF_EBCDIC_READER_PORT": 3506}  # of the normal MVS
TSO_PORT, READER_PORT, EBCDIC_READER_PORT = (int(os.environ.get(key, port)) for key, port in PORTS.items())
# (EBCDIC reader: JES2 READER2, device 10C, for binary decks)
NORMAL_PORTS = set(PORTS.values())
# Jobs and terminals go where the ports lead, whatever MF_HOME says: any normal port means the demonstration data.
IS_NORMAL = bool(NORMAL_PORTS & {TSO_PORT, READER_PORT, EBCDIC_READER_PORT})

PRINTER1 = MVS_HOME / "prt/prt00e.txt"  # JES2 PRINTER1, SYSOUT class A (job output)
PRINTER2 = MVS_HOME / "prt/prt00f.txt"  # JES2 PRINTER2, SYSOUT class Z (report DD)
HARDCOPY = MVS_HOME / "log/hardcopy.log"  # MVS hardcopy console log
HERCULES_BIN = "/opt/homebrew/bin/hercules"
HERCULES_LOG = MVS_HOME / "log/hercules.log"  # written via -o by ipl.py
TMUX = "/opt/homebrew/bin/tmux"
TMUX_SESSION = os.environ.get("MF_TMUX_SESSION", "mvs")

RESULTS = Path(os.environ.get("MF_RESULTS", REPO / "results"))
JOBS_DIR = RESULTS / "jobs"
# Locks are shared by every checkout (git worktrees of experiments included), so they live outside the repo.
LOCK_DIR = Path(os.environ.get("MF_LOCK_DIR", Path.home() / "mainframe" / ".locks"))
LOCK_FILE = LOCK_DIR / "mainframe.lock"  # one job submission at a time (reader/printer)
EXPERIMENT_LOCK = LOCK_DIR / "experiment.lock"  # one MVS-using experiment at a time (shared HERC02.BANK.* data)

REFUSAL = "invalid sandbox_path value"  # what argparse prints when sandbox_path refuses an argument


def sandbox_path(arg: str) -> str:
    """argparse type for "PATH" or "KEY=PATH": evaluation agents (MF_CONFINE=<sandbox>) may only name files in there."""
    root = os.environ.get("MF_CONFINE")
    if root and not Path(arg.split("=", 1)[-1]).resolve().is_relative_to(Path(root).resolve()):
        raise ValueError(arg)
    return arg
