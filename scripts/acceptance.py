"""Common acceptance suite (docs/reviews/00-improvement-plan-index.md) in parallel: MVS suites on the staging copies, the rest here.

Usage: uv run scripts/acceptance.py [--copies abc] [--only TEXT]
The copies must be running (scripts/staging.py). Each takes the next suite when it is free; the normal MVS gets no test job.
Evidence: results/acceptance/<time>/ (one log per suite, summary.json). Exit: 0 all pass | 2 any failure | 4 a copy is not healthy
"""
import argparse
import json
import platform
import queue
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import equivalence
import onlinetest
from mflib import chain, config, jobs

HERE = config.REPO / "scripts"
ONLINE = [["onlinetest.py", name] for name in onlinetest.SCENARIOS]
WORKFLOW = [["equivalence.py", name] for name in equivalence.cases()]
BANK = [["banktest.py", p.parent.name] for p in sorted(config.REPO.glob("tests/banking/*/case.json"))]
SLOW = ["guards", "main", "failures", "volume", "interest"]  # started first, so that no copy is left with a long one at the end
MVS = sorted([*ONLINE, *WORKFLOW, *BANK, ["regress.py", "payroll"]], key=lambda m: SLOW.index(m[1]) if m[1] in SLOW else len(SLOW))
MODERN = json.loads((config.REPO / "modernization/banking/implementations.json").read_text())
LOCAL = [["-m", "unittest", "discover", "-s", "tests/unit"], [str(HERE / "analyse.py"), "--check"],
         *([str(HERE / "banktest.py"), "--impl", name] for name in MODERN),
         *([str(HERE / "equivalence.py"), "--impl", name] for name in ("dotnet", "web")), [str(HERE / "webtest.py")]]


class AcceptanceRun:
    def __init__(self) -> None:
        self.out = config.RESULTS / "acceptance" / time.strftime("%Y%m%d-%H%M%S")
        self.out.mkdir(parents=True)
        self.results: dict[str, dict] = {}

    def run(self, where: str, args: list[str], command: list[str]) -> None:
        name = suite_name(args)
        started = time.time()
        with open(self.out / f"{name.replace(' ', '_').replace('/', '-')}.log", "w") as log:
            code = subprocess.run(command, cwd=config.REPO, stdout=log, stderr=subprocess.STDOUT).returncode
        self.results[name] = {"exit": code, "where": where, "seconds": round(time.time() - started)}
        print(f"{'PASS' if code == 0 else 'FAIL'}  {name}  ({where}, {self.results[name]['seconds']} s, exit {code})", flush=True)

    def run_queue(self, copy: str, todo: "queue.Queue[list[str]]") -> None:
        while True:
            try:
                args = todo.get_nowait()
            except queue.Empty:
                return
            self.run(f"copy {copy}", args, staging(copy, args))

    def run_all(self, copies: str, mvs: list[list[str]], local: list[list[str]]) -> None:
        """MVS suites on the copies, one at a time on each; at the same time the local suites, two at a time."""
        todo: queue.Queue[list[str]] = queue.Queue()
        for args in mvs:
            todo.put(args)
        threads = [threading.Thread(target=self.run_queue, args=(copy, todo)) for copy in copies]
        for t in threads:
            t.start()
        with ThreadPoolExecutor(2) as pool:
            for args in local:
                pool.submit(self.run, "Mac", args, [sys.executable, *args])
        for t in threads:
            t.join()


def suite_name(args: list[str]) -> str:
    return " ".join(a.removeprefix(f"{HERE}/") for a in args)


def environment() -> dict[str, str]:
    """What the run used; TK5 and KICKS cannot be asked for their version."""
    hercules = subprocess.run(["hercules", "--version"], capture_output=True, text=True)
    version = re.search(r"Hercules version (\S+)", hercules.stdout + hercules.stderr)
    return {"mvs": "MVS 3.8j, TK5", "kicks": "KICKS for TSO 1.5.0", "hercules": version[1] if version else "unknown",
            "python": platform.python_version(), "machine": f"{platform.system()} {platform.machine()}"}


def staging(copy: str, args: list[str]) -> list[str]:
    return [sys.executable, str(HERE / "staging.py"), "--name", copy, "run", *args]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copies", default="abc")
    ap.add_argument("--only", default="", help="only suites whose name contains TEXT")
    a = ap.parse_args()
    if not a.copies:
        ap.error("--copies needs at least one copy")
    for copy in a.copies:
        for check in ("status.py", "inflight.py"):
            if subprocess.run(staging(copy, [check]), capture_output=True).returncode:
                print(f"copy {copy} is not ready: uv run scripts/staging.py --name {copy} run {check}", file=sys.stderr)
                return jobs.INFRA
    mvs, local = ([args for args in suites if a.only in " ".join(args)] for suites in (MVS, LOCAL))
    if not mvs + local:
        ap.error(f"no suite contains {a.only!r}")
    acceptance, commit = AcceptanceRun(), chain.git_head()
    acceptance.run_all(a.copies, mvs, local)
    (acceptance.out / "summary.json").write_text(json.dumps({"commit": commit, "environment": environment(), "suites": acceptance.results}, indent=2) + "\n")
    planned, passed = len(mvs + local), sum(r["exit"] == 0 for r in acceptance.results.values())
    print(f"{passed}/{planned} suites pass  commit {commit}  evidence: {acceptance.out}")
    return jobs.OK if passed == planned else jobs.FAILED


if __name__ == "__main__":
    sys.exit(main())
