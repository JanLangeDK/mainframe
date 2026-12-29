"""Run modern implementations of the banking batch jobs locally (Phase F), with the same scheduler rules as the MVS
chain (chain.plan, chain.MAX_RC). Contract: modernization/banking/CONTRACT.md.

An implementation is a command registered in modernization/banking/implementations.json. Per job it is called as
    CMD JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
stdout = the job's report (empty: the job prints none), exit status = highest step return code, stderr lines
'ABEND STEP:CODE' / 'NOT EXECUTED STEP' = abends and steps skipped by COND (anything else is diagnostics).
"""
import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import chain, config, jobs

MODERN = config.REPO / "modernization" / "banking"
REGISTRY = MODERN / "implementations.json"
CONTRACT_RCS = (0, 4, 8, 12, 16)  # return codes a job may give (CONTRACT.md); anything else is a process failure


def registry() -> dict:
    return json.loads(REGISTRY.read_text())


def build(name: str) -> None:
    """Run the implementation's build command, if any (compiled languages)."""
    cmd = registry()[name].get("build")
    if cmd:
        subprocess.run(cmd, cwd=config.REPO, check=True, capture_output=True, text=True)


@dataclass
class Outcome:
    job: str
    number: int
    max_rc: int
    abends: list[str] = field(default_factory=list)
    not_executed: list[str] = field(default_factory=list)
    report: str | None = None
    elapsed: float = 0.0
    cpu: float = 0.0
    diagnostics: str = ""

    def exit_code(self, max_rc: int = 4) -> int:
        if self.abends or self.not_executed or self.max_rc not in CONTRACT_RCS:  # e.g. a crash (traceback: 1)
            return jobs.FAILED
        return jobs.OK if self.max_rc <= max_rc else jobs.RC_HIGH

    def summary(self) -> str:
        abends = f" ABEND {','.join(self.abends)}" if self.abends else ""
        skipped = f" NOT EXECUTED {','.join(self.not_executed)}" if self.not_executed else ""
        return f"{self.job} #{self.number}: RC {self.max_rc}{abends}{skipped}  {self.elapsed:.3f}s"

    def entry(self) -> dict:
        return {"job": self.job, "number": self.number, "max_rc": self.max_rc, "abends": self.abends,
                "report": self.report, "elapsed": self.elapsed, "cpu": self.cpu}


class Runner:
    """One implementation, one data directory, numbered jobs; reports saved under `out`."""

    def __init__(self, name: str, data: Path, out: Path):
        self.cmd = registry()[name]["run"]
        self.data, self.out, self.count = data, out, 0
        data.mkdir(parents=True, exist_ok=True)
        out.mkdir(parents=True, exist_ok=True)

    def job(self, job: str, date: str = "", sets: dict | None = None, files: dict | None = None) -> Outcome:
        self.count += 1
        args = [*self.cmd, job, "--data", str(self.data)] + (["--date", date] if date else [])
        args += [a for k, v in (sets or {}).items() for a in ("--set", f"{k}={v}")]
        args += [a for k, v in (files or {}).items() for a in ("--file", f"{k}={Path(v).resolve()}")]
        before, start = os.times(), time.perf_counter()
        p = subprocess.run(args, cwd=config.REPO, capture_output=True, text=True)
        elapsed, after = time.perf_counter() - start, os.times()
        o = Outcome(job, self.count, p.returncode, elapsed=round(elapsed, 4),
                    cpu=round(after.children_user + after.children_system
                              - before.children_user - before.children_system, 4))
        o.abends = re.findall(r"^ABEND (\S+)$", p.stderr, re.M)
        o.not_executed = re.findall(r"^NOT EXECUTED (\S+)$", p.stderr, re.M)
        o.diagnostics = p.stderr[-2000:]
        if p.stdout:
            path = self.out / f"{self.count:02d}-{job}.report.txt"
            path.write_text(p.stdout)
            o.report = str(path)
        print(o.summary())
        return o

    def day(self, day: str, transactions: Path | None, restart: bool = False) -> tuple[int, list[Outcome]]:
        """The chain for one business date, stopping at the first job that is not verified (as chain.run_day)."""
        done, code = [], jobs.OK
        files = {"TRANSACTIONS": transactions} if transactions else {}
        for job in chain.plan(day, restart):
            o = self.job(job, day, files=files if job == "BKVAL" else None)
            done.append(o)
            code = o.exit_code(chain.MAX_RC.get(job, 4))
            if code:
                break
        return code, done


SOURCE_SUFFIXES = (".py", ".cs", ".java", ".rs")


def source_lines(name: str) -> tuple[int, int]:
    """(files, non-blank lines) of an implementation's own source code."""
    files = [p for p in (config.REPO / registry()[name]["source"]).rglob("*")
             if p.suffix in SOURCE_SUFFIXES and not {"bin", "obj", "out", "target"} & set(p.parts)]
    return len(files), sum(1 for f in files for line in f.read_text().splitlines() if line.strip())


def latest_results(name: str) -> Path | None:
    """The newest banktest evidence of an implementation recorded from committed code (not '-dirty')."""
    runs = sorted((config.REPO / "results" / "banktest" / name).glob("*/results.json"))
    clean = [r for r in runs if not json.loads(r.read_text())[0]["commit"].endswith("-dirty")]
    return clean[-1] if clean else None


def _total(jobs_: list[dict], key: str) -> float:
    return round(sum(j.get(key, 0) for j in jobs_), 3)


def summary(name: str) -> dict:
    """One implementation's latest banktest evidence: cases, golden matches, job count, elapsed and CPU seconds."""
    impl = registry()[name]
    files, lines = source_lines(name)
    path = latest_results(name)
    cases = json.loads(path.read_text()) if path else []
    all_jobs = [j for c in cases for j in c["reports"]]
    volume = [j for c in cases if c["case"] == "volume" for j in c["reports"]]
    return {"name": name, "language": impl["language"], "strategy": impl["strategy"], "files": files, "lines": lines,
            "cases": len(cases), "passed": sum(c["ok"] for c in cases),
            "golden": sum(c["golden"] == "match" for c in cases), "jobs": len(all_jobs),
            "elapsed": _total(all_jobs, "elapsed"), "cpu": _total(all_jobs, "cpu"),
            "volume_elapsed": _total(volume, "elapsed"),
            "commit": cases[0]["commit"] if cases else None, "evidence": str(path) if path else None}
