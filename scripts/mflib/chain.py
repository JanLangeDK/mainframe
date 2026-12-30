"""Banking batch chain for one business date (BR-O01..O03, decision D-013).

Jobs run one at a time; each is submitted only after the previous one is verified (RC <= 4, no abend, no JCL
error). Every run leaves an evidence record in results/bank/ with the JES2 job numbers, results and reports.
"""
import calendar
import json
import subprocess
import time
from datetime import date
from pathlib import Path

from . import config, jobs

BANK = config.REPO / "banking"
CHAIN_DIR = config.RESULTS / "bank"
DAILY = ["BKVAL", "BKBKUP", "BKPOST", "BKINT", "BKREC", "BKSTM", "BKEXC", "BKCOMIT"]
RESTART_FROM = "BKPOST"
MONTH_END_ONLY = {"BKSTM"}
# Highest acceptable step RC per job (default 4). BKREST must restore cleanly: CC 4 there means a REPRO was skipped.
MAX_RC = {"BKREST": 0}
# Production values of placeholders that tests may override (e.g. a small HISTSPC to force an out-of-space abend).
DEFAULTS = {"HISTSPC": "(TRK,(30,30))", "COMTSPC": "(TRK,(30,30))"}


def month_end(day: str) -> bool:
    d = date(int(day[:4]), int(day[4:6]), int(day[6:]))
    return d.day == calendar.monthrange(d.year, d.month)[1]


def job_jcl(job: str, values: dict[str, str]) -> str:
    """banking/jcl/JOB.jcl with each {KEY} replaced; refuses unreplaced placeholders. A placeholder line whose value
    is empty is removed (a blank instream line would be a blank card)."""
    text = (BANK / "jcl" / f"{job}.jcl").read_text()
    for key, value in (DEFAULTS | values).items():
        text = text.replace("{" + key + "}\n", value + "\n" if value else "").replace("{" + key + "}", value)
    if "{" in text:
        raise ValueError(f"unsubstituted placeholder in {job}.jcl")
    return text


def report_path(run: jobs.Run) -> str | None:
    return str(run.output.with_suffix(".report.txt")) if run.job.report is not None else None


def plan(day: str, restart: bool) -> list[str]:
    """Jobs to run: the daily chain, month-end jobs only at month end; a restart restores and resumes at BKPOST."""
    chain = [j for j in DAILY if j not in MONTH_END_ONLY or month_end(day)]
    return ["BKREST", *chain[chain.index(RESTART_FROM):]] if restart else chain


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=config.REPO).stdout.strip()


def git_head() -> str:
    """HEAD commit, with '-dirty' when code or tests differ from it, new files included (uncommitted code)."""
    dirty = _git("status", "--porcelain", "--", "banking", "modernization", "scripts", "tests")
    return _git("rev-parse", "HEAD") + ("-dirty" if dirty else "")


def save(record: dict) -> Path:
    CHAIN_DIR.mkdir(parents=True, exist_ok=True)
    out = CHAIN_DIR / f"{record['date']}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(json.dumps(record, indent=2) + "\n")
    return out


def run_day(day: str, transactions: str, restart: bool = False, jcl=job_jcl) -> tuple[int, dict]:
    """Run the chain for `day`; stop at the first job that is not verified. Returns (exit code, evidence record).
    `jcl(job, values)` makes each deck (the online pilot runs the same jobs on its own datasets)."""
    record = {"date": day, "restart": restart, "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "commit": git_head(), "jobs": []}
    code = jobs.OK
    for job in plan(day, restart):
        try:
            run = jobs.submit_and_wait(jcl(job, {"DATE": day, "TRANSACTIONS": transactions}), 600)
        except jobs.JobTimeout as e:
            save(record | {"exit": jobs.TIMEOUT, "unknown": f"{job}: {e}"})
            raise
        code = jobs.exit_code(run, MAX_RC.get(job, 4))
        print(jobs.describe(run))
        record["jobs"].append({"job": job, "number": run.job.number, "max_rc": run.result.max_rc,
                               "abends": run.result.abends, "exit": code,
                               "evidence": run.summary.name, "report": report_path(run)})
        if code:
            break
    record["exit"] = code
    out = save(record)
    print(f"chain {day}: {'OK' if code == jobs.OK else 'STOPPED'}  evidence: {out}")
    return code, record
