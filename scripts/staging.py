"""Second MVS for tests: a restored backup on its own disks and ports, beside the normal installation.

Usage: uv run scripts/staging.py create ARCHIVE     restore ARCHIVE to ~/mainframe/staging/NAME (must not exist) and move its ports
       uv run scripts/staging.py run SCRIPT [ARG...]    run a script of this directory against it, e.g. ipl.py, banktest.py posting
       --name NAME before the action chooses another copy (default a; b, c, ... get other ports)
Exit:  that of the script; create: 0 ok | 2 checksum mismatch | 5 refused
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "mainframe/staging"
SCRIPTS = Path(__file__).resolve().parent


def shift(name: str) -> int:
    """a -> 10000, b -> 11000, ...: every port of the copy is the normal one plus this."""
    return 10000 + 1000 * (ord(name) - ord("a"))


def environment(name: str) -> dict[str, str]:
    ports = {"MF_TSO_PORT": 3270, "MF_READER_PORT": 3505, "MF_EBCDIC_READER_PORT": 3506}
    home = ROOT / name
    return {"MF_HOME": str(home), "MF_LOCK_DIR": str(home / "locks"), "MF_TMUX_SESSION": f"mvs-{name}",
            "MF_RESULTS": str(SCRIPTS.parent / "results" / f"staging-{name}"),
            **{key: str(port + shift(name)) for key, port in ports.items()}}


def move_ports(text: str, offset: int) -> str:
    """Add `offset` to every listener port of a Hercules configuration or tk5.parm."""
    return re.sub(r"(PORT:=|(?:127\.0\.0\.1|localhost):)(\d+)", lambda m: m[1] + str(int(m[2]) + offset), text)


def create(name: str, archive: Path) -> int:
    home = ROOT / name
    if home.exists():
        print(f"refused: {home} exists", file=sys.stderr)
        return 5
    code = run(name, ["backup.py", "restore", str(archive.resolve()), "--confirm"])
    if code == 0:
        for file in ("conf/tk5.cnf", "local_conf/tk5.parm", "local_conf/tk5_lab.cnf"):
            path = home / file
            path.write_text(move_ports(path.read_text(), shift(name)))
        (home / "locks").mkdir()
    return code


def run(name: str, command: list[str]) -> int:
    return subprocess.run([sys.executable, str(SCRIPTS / command[0]), *command[1:]],
                          env=os.environ | environment(name)).returncode


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="a", choices=list("abc"))
    ap.add_argument("action", choices=["create", "run"])
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if not a.rest:
        ap.error("ARCHIVE or SCRIPT missing")
    return create(a.name, Path(a.rest[0])) if a.action == "create" else run(a.name, a.rest)


if __name__ == "__main__":
    sys.exit(main())
