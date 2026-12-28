"""Paths and ports for the local TK5 installation (override via environment)."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MVS_HOME = Path(os.environ.get("MF_HOME", Path.home() / "mainframe/tk5/mvs-tk5"))
HOST = "127.0.0.1"
TSO_PORT = int(os.environ.get("MF_TSO_PORT", 3270))
READER_PORT = int(os.environ.get("MF_READER_PORT", 3505))

PRINTER1 = MVS_HOME / "prt/prt00e.txt"  # JES2 PRINTER1, SYSOUT class A (job output)
PRINTER2 = MVS_HOME / "prt/prt00f.txt"  # JES2 PRINTER2, SYSOUT class Z (report DD)
HARDCOPY = MVS_HOME / "log/hardcopy.log"  # MVS hardcopy console log
HERCULES_BIN = "/opt/homebrew/bin/hercules"
HERCULES_LOG = MVS_HOME / "log/hercules.log"  # written via -o by ipl.py
TMUX = "/opt/homebrew/bin/tmux"
TMUX_SESSION = "mvs"

RESULTS = REPO / "results"
JOBS_DIR = RESULTS / "jobs"
LOCK_FILE = RESULTS / ".mainframe.lock"
