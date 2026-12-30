"""Common acceptance suite (docs/reviews/00-improvement-plan-index.md) in parallel: MVS suites on the staging copies, the rest here.

Usage: uv run scripts/acceptance.py [--copies abc] [--only TEXT]
The copies must be running (scripts/staging.py). Each takes the next suite when it is free; the normal MVS gets no test job.
Evidence: results/acceptance/<time>/ (one log per suite, summary.json). Exit: 0 all pass | 2 any failure | 4 a copy is not healthy
"""
import argparse
import json
import queue
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import onlinetest
from mflib import chain, config, jobs

HERE = config.REPO / "scripts"
ONLINE = [["onlinetest.py", name] for name in onlinetest.SCENARIOS]
BANK = [["banktest.py", p.parent.name] for p in sorted(config.REPO.glob("tests/banking/*/case.json"))]
SLOW = ["guards", "main", "failures", "volume", "interest"]  # started first, so that no copy is left with a long one at the end
MVS = sorted([*ONLINE, *BANK, ["regress.py", "payroll"]], key=lambda m: SLOW.index(m[1]) if m[1] in SLOW else len(SLOW))
MODERN = json.loads((config.REPO / "modernization/banking/implementations.json").read_text())
LOCAL = [["-m", "unittest", "discover", "-s", "tests/unit"], [str(HERE / "analyse.py"), "--check"],
         *([str(HERE / "banktest.py"), "--impl", name] for name in MODERN)]


class Suite:
    def __init__(self) -> None:
        self.out = config.RESULTS / "acceptance" / time.strftime("%Y%m%d-%H%M%S")
        self.out.mkdir(parents=True)
        self.results: dict[str, dict] = {}

    def run(self, where: str, args: list[str], command: list[str]) -> None:
        name = " ".join(a.removeprefix(f"{HERE}/") for a in args)
        started = time.time()
        with open(self.out / f"{name.replace(' ', '_').replace('/', '-')}.log", "w") as log:
            code = subprocess.run(command, cwd=config.REPO, stdout=log, stderr=subprocess.STDOUT).returncode
        self.results[name] = {"exit": code, "where": where, "seconds": round(time.time() - started)}
        print(f"{'PASS' if code == 0 else 'FAIL'}  {name}  ({where}, {self.results[name]['seconds']} s, exit {code})", flush=True)

    def work(self, copy: str, todo: "queue.Queue[list[str]]") -> None:
        while True:
            try:
                args = todo.get_nowait()
            except queue.Empty:
                return
            self.run(f"copy {copy}", args, staging(copy, args))


def staging(copy: str, args: list[str]) -> list[str]:
    return [sys.executable, str(HERE / "staging.py"), "--name", copy, "run", *args]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copies", default="abc")
    ap.add_argument("--only", default="", help="only suites whose name contains TEXT")
    a = ap.parse_args()
    for copy in a.copies:
        if subprocess.run(staging(copy, ["status.py"]), capture_output=True).returncode:
            print(f"copy {copy} is not healthy: uv run scripts/staging.py --name {copy} run status.py", file=sys.stderr)
            return jobs.INFRA
    suite, commit = Suite(), chain.git_head()
    todo: queue.Queue[list[str]] = queue.Queue()
    for args in (m for m in MVS if a.only in " ".join(m)):
        todo.put(args)
    threads = [threading.Thread(target=suite.work, args=(copy, todo)) for copy in a.copies]
    for t in threads:
        t.start()
    with ThreadPoolExecutor(2) as pool:
        for args in (m for m in LOCAL if a.only in " ".join(m)):
            pool.submit(suite.run, "Mac", args, [sys.executable, *args])
    for t in threads:
        t.join()
    (suite.out / "summary.json").write_text(json.dumps({"commit": commit, "suites": suite.results}, indent=2) + "\n")
    failed = [name for name, r in suite.results.items() if r["exit"]]
    print(f"{len(suite.results) - len(failed)}/{len(suite.results)} suites pass  commit {commit}  evidence: {suite.out}")
    return jobs.FAILED if failed else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
