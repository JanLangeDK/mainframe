"""Cold backup / restore of the TK5 installation (DASD + configuration). Hercules must be stopped.

Usage: uv run scripts/backup.py create                       -> ~/mainframe/backups/tk5-YYYYmmdd-HHMMSS.tar.gz (+ .sha256)
       uv run scripts/backup.py list
       uv run scripts/backup.py verify ARCHIVE
       uv run scripts/backup.py restore ARCHIVE --confirm    current dasd/conf moved aside, never deleted
       MF_HOME=NEWDIR uv run scripts/backup.py restore ARCHIVE --confirm    separate copy, the installation is not touched
Exit:  0 ok | 2 checksum mismatch | 5 refused (Hercules running / no --confirm)
"""
import argparse
import hashlib
import os
import sys
import tarfile
import time
from pathlib import Path

from mflib import config, jobs
from status import hercules_pids

BACKUPS = Path(os.environ.get("MF_BACKUPS", Path.home() / "mainframe/backups"))
CONTENT = ["dasd", "conf", "local_conf", "scripts", "local_scripts", "unattended", "mvs_arm64"]
RUNTIME = ["log", "prt", "pch", "hercules/httproot"]  # Hercules writes or opens these; their content is not backed up


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def create() -> int:
    BACKUPS.mkdir(parents=True, exist_ok=True)
    archive = BACKUPS / f"tk5-{time.strftime('%Y%m%d-%H%M%S')}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name in CONTENT:
            tar.add(config.MVS_HOME / name, arcname=name)
    Path(f"{archive}.sha256").write_text(f"{sha256(archive)}  {archive.name}\n")
    print(f"backup: {archive} ({archive.stat().st_size / 1e6:.0f} MB)")
    return jobs.OK


def verify(archive: Path) -> int:
    expected = Path(f"{archive}.sha256").read_text().split()[0]
    ok = sha256(archive) == expected
    print(f"{archive.name}: {'checksum OK' if ok else 'CHECKSUM MISMATCH'}")
    return jobs.OK if ok else jobs.FAILED


def restore(archive: Path) -> int:
    if verify(archive):
        return jobs.FAILED
    aside = config.MVS_HOME / f"pre-restore-{time.strftime('%Y%m%d-%H%M%S')}"
    aside.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        names = {m.name.split("/")[0] for m in tar.getmembers()}
        for name in sorted(names & set(CONTENT)):
            if (config.MVS_HOME / name).exists():
                (config.MVS_HOME / name).rename(aside / name)
        tar.extractall(config.MVS_HOME, filter="data")
    for name in RUNTIME:
        (config.MVS_HOME / name).mkdir(parents=True, exist_ok=True)
    print(f"restored {archive.name} to {config.MVS_HOME}; previous files kept in {aside}")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["create", "list", "verify", "restore"])
    ap.add_argument("archive", nargs="?", type=Path)
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if a.action == "list":
        for p in sorted(BACKUPS.glob("tk5-*.tar.gz")):
            print(f"{p}  {p.stat().st_size / 1e6:.0f} MB")
        return jobs.OK
    if a.action == "verify":
        return verify(a.archive)
    if hercules_pids():
        print("refused: Hercules is running; shut down first (cold backup only, DASD must be consistent)",
              file=sys.stderr)
        return jobs.USAGE
    if a.action == "create":
        return create()
    if not a.confirm:
        print("refused: restore replaces DASD; re-run with --confirm after human approval", file=sys.stderr)
        return jobs.USAGE
    return restore(a.archive)


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
