"""Tests of the .NET online bank as a running web application: starts it on this computer with temporary data. No MVS.

Usage: uv run scripts/webtest.py [host]     (default: every part)
host: start, health, only this computer, clean stop, data kept over a restart, damaged data never replaced.
Exit: 0 all pass | 2 any failure
"""
import argparse
import http.client
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import dotnetbank
from mflib import jobs

PORT = 15080  # not the port people use (5080); qarun.py opens exactly this one
OPEN_TO_ALL = {"ASPNETCORE_URLS": "http://0.0.0.0:15081", "Kestrel__Endpoints__Open__Url": "http://0.0.0.0:15082", "PORT": "15083", "DATA": "/nowhere"}


class Host:
    """The running application; leaving the block stops it as Ctrl+C does."""

    def __init__(self, data: Path, **env: str):
        self.command = [*dotnetbank.program("Web", "Bank.Web"), "--port", str(PORT), "--data", str(data)]
        self.env = os.environ | env

    def __enter__(self) -> "Host":
        self.log = tempfile.TemporaryFile("w+")
        self.process = subprocess.Popen(self.command, env=self.env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(200):
            if self.process.poll() is not None:
                break
            try:
                self.get("/health")
                return self
            except ConnectionRefusedError:
                time.sleep(0.05)
        self.__exit__()
        self.log.seek(0)
        raise RuntimeError(f"the application did not start:\n{self.log.read()[-1500:]}")

    def __exit__(self, *_) -> None:
        self.process.terminate()
        self.exit = self.process.wait(20)

    def get(self, path: str, host: str = f"localhost:{PORT}") -> tuple[int, str]:
        connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=20)
        connection.request("GET", path, headers={"Host": host})
        answer = connection.getresponse()
        return answer.status, answer.read().decode()

    def sockets(self) -> set[str]:
        """Every address the process has open."""
        listed = subprocess.run(["lsof", "-nP", "-a", "-p", str(self.process.pid), "-i", "-Fn"], capture_output=True, text=True).stdout
        return {line[1:] for line in listed.splitlines() if line.startswith("n")}


def host_checks(folder: Path) -> dict[str, bool]:
    document = folder / "bank.json"
    with Host(folder, **OPEN_TO_ALL) as first:
        checks = {"health answers without MVS": first.get("/health") == (200, '{"status":"ok"}'),
                  "listens on this computer only, whatever the environment says": first.sockets() == {f"127.0.0.1:{PORT}", f"[::1]:{PORT}"},
                  "a request in the name of another site is refused": first.get("/health", host="bank.example")[0] == 400}
    created = document.read_bytes()
    checks |= {"stops cleanly": first.exit == 0, "the first start creates the synthetic data": len(json.loads(created)["Loaded"]) > 0}
    with Host(folder) as second:
        second.get("/health")
    checks["a restart keeps the data"] = second.exit == 0 and document.read_bytes() == created
    with Host(folder) as third:
        document.write_text("damaged")
        checks["health notices damaged data"] = third.get("/health")[0] == 503
    checks |= {f"data that is {text!r} stops the start and is not replaced": refused(folder, document, text) for text in ("damaged", "null", "{}")}
    return checks


def refused(folder: Path, document: Path, text: str) -> bool:
    document.write_text(text)
    try:
        with Host(folder):
            return False
    except RuntimeError:
        return document.read_text() == text


PARTS = {"host": host_checks}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("parts", nargs="*", choices=[*PARTS, []])
    names = ap.parse_args().parts or list(PARTS)
    dotnetbank.build()
    failed = 0
    for name in names:
        with tempfile.TemporaryDirectory(prefix="bank-") as folder:
            for check, ok in PARTS[name](Path(folder)).items():
                print(f"{'PASS' if ok else 'FAIL'}  {name}: {check}", flush=True)
                failed += not ok
    return jobs.FAILED if failed else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
