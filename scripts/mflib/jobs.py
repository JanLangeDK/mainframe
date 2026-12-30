"""Submit JCL, wait for its printed output, save evidence and parse results."""
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import config, credentials, inflight, lock, parse, reader, spool

# Exit codes shared by all CLI scripts.
OK, RC_HIGH, FAILED, TIMEOUT, INFRA, USAGE = 0, 1, 2, 3, 4, 5

JOBCARD = re.compile(r"^//([A-Z@#$][A-Z0-9@#$]{0,7})\s+JOB\b")
USER = re.compile(r"\bUSER=([A-Z@#$][A-Z0-9@#$]{0,7})")


@dataclass
class Run:
    job: spool.Job
    result: parse.Result
    output: Path
    summary: Path


def job_statement(jcl: str) -> str:
    """The JOB card plus its continuation cards (operands ending in ',')."""
    cards = []
    for card in jcl.splitlines():
        cards.append(card[:72])
        if not card[:72].rstrip().endswith(","):
            break
    return " ".join(cards)


def lint(jcl: str) -> None:
    """JCL statements must end by column 71; a non-blank column 72 means continuation."""
    long = [n for n, c in enumerate(jcl.splitlines(), 1) if c.startswith("//") and not c.startswith("//*") and len(c.rstrip()) > 71]
    if long:
        raise ValueError(f"JCL cards exceed column 71: {long}")


def jobname(jcl: str) -> str:
    lint(jcl)
    m = JOBCARD.match(jcl)
    if not m:
        raise ValueError("first card must be a JOB card: //NAME JOB ...")
    if "MSGCLASS=A" not in job_statement(jcl):
        raise ValueError("job card must specify MSGCLASS=A (output is collected from PRINTER1)")
    return m.group(1)


def with_credentials(jcl: str, lookup=credentials.password) -> str:
    """Deck to submit: `USER=name` on the job card gets `,PASSWORD=` from Keychain (JES2 blanks it in listings)."""
    if "PASSWORD=" in jcl.upper():
        raise ValueError("JCL must not contain PASSWORD=; it is added at submit time from Keychain")
    m = USER.search(job_statement(jcl))
    if not m:
        return jcl
    pw = lookup(m[1])
    if not pw:
        raise ValueError(f"no Keychain password for {m[1]} (service {credentials.SERVICE})")
    deck = jcl.replace(m[0], f"{m[0]},PASSWORD={pw.upper()}", 1)  # TSO folds input to upper case; JCL does not
    if any(len(c.rstrip()) > 71 for c in deck.splitlines() if "PASSWORD=" in c):
        raise ValueError("job card with password would exceed column 71; put USER= on its own short card")
    return deck


class JobTimeout(Exception):
    pass


class Unresolved(JobTimeout):
    """An earlier submission has an unknown outcome; nothing was submitted now."""


READ_TIMEOUT = 60  # seconds for JES2 to read the deck ($HASP100) after the socket closes


def report_dds(jcl: str) -> int:
    n = jcl.count("SYSOUT=Z")
    if n > 1:
        raise ValueError("at most one SYSOUT=Z (report) DD per job: class Z output is captured as one dataset")
    return n


def submit_and_wait(jcl: str, timeout: float = 300, binary: bytes | None = None) -> Run:
    """Serialised under the mainframe lock: submit, learn the JES2 job number, collect output.

    `binary` replaces the reader.BINARY card and sends the deck through the EBCDIC reader.
    Raises JobTimeout (with the stage reached) instead of returning partial results. The job may then still run: further
    submissions raise Unresolved until scripts/inflight.py has settled it.
    """
    name, wants_report = jobname(jcl), report_dds(jcl)
    with lock.mainframe_lock(timeout=timeout):
        refuse_if_unresolved(name)
        deck = with_credentials(jcl)
        record = inflight.begin(name, bool(wants_report))
        send(deck, binary)
        run = save(collect(record, timeout))
        inflight.clear()
    return run


def refuse_if_unresolved(name: str) -> None:
    if earlier := inflight.load():
        raise Unresolved(f"{name} NOT submitted: the outcome of {earlier['job']} (JES2 job {earlier['number'] or 'unknown'}, "
                         f"{earlier['started']}) is not known. See: uv run scripts/inflight.py")


def send(deck: str, binary: bytes | None) -> None:
    try:
        if binary is None:
            reader.submit(deck)
        else:
            reader.submit_binary(deck, binary)
    except (ConnectionRefusedError, ValueError):  # nothing was sent; any other error leaves the outcome open
        inflight.clear()
        raise


def collect(record: dict, timeout: float) -> spool.Job:
    """Wait for the job number, the output and the report; JobTimeout names the stage that was not reached."""
    name, offsets = record["job"], record["offsets"]
    number = spool.wait_for_number(name, offsets["hardcopy"], READ_TIMEOUT)
    if number is None:
        raise JobTimeout(f"JES2 did not read {name} within {READ_TIMEOUT}s (reader 00C / JES2 down?)")
    inflight.identified(record, number)
    job = spool.wait_for_job(name, number, offsets["printer1"], timeout)
    if job is None:
        raise JobTimeout(f"{name} is JES2 job {number} but its output was not complete on PRINTER1 within "
                         f"{timeout:.0f}s. Do not submit it again: uv run scripts/inflight.py")
    result = parse.parse(job.text)
    if record["report"] and result.completed():
        job.report = spool.wait_for_report(name, number, offsets["printer2"], 60 if result.report_due() else 5)
        if job.report is None and result.report_due():
            raise JobTimeout(f"{name} (job {number}) report (SYSOUT=Z) not found on PRINTER2")
    return job


def save(job: spool.Job) -> Run:
    """Keep the output as evidence, with passwords masked."""
    job.text = credentials.redact(job.text)
    job.report = job.report and credentials.redact(job.report)
    config.JOBS_DIR.mkdir(parents=True, exist_ok=True)
    stem = config.JOBS_DIR / f"{job.name}-JOB{job.number:05d}-{time.strftime('%Y%m%d-%H%M%S')}"
    result = parse.parse(job.text)
    out, summ = stem.with_suffix(".txt"), stem.with_suffix(".json")
    out.write_text(job.text)
    meta = {"job": job.name, "number": job.number, "output": out.name}
    if job.report is not None:
        rep = stem.with_suffix(".report.txt")
        rep.write_text(job.report)
        meta["report"] = rep.name
    summ.write_text(json.dumps(meta | result.to_dict(), indent=2))
    return Run(job, result, out, summ)


def describe(run: Run) -> str:
    r = run.result
    lines = [f"JOB {run.job.name} (JES2 job {run.job.number}) -> {'OK' if r.ok() else 'NOT OK'}  max RC={r.max_rc}"]
    lines += [f"  step {s.step:<8} {s.proc or '':<8} {s.program:<9} "
              f"{'ABEND ' + s.abend if s.abend else f'RC={s.rc:04d}'}" for s in r.steps]
    lines += ["  CUT OFF: MVS stopped while the job ran; steps not listed here did not run"] if r.cut_off else []
    lines += [f"  NOT EXECUTED: {s}" for s in r.not_executed]
    lines += [f"  JCL ERROR: {e}" for e in r.jcl_errors]
    lines += [f"  RUNTIME: {e}" for e in r.runtime_errors]
    lines += [f"  card {d['card']}: {d['id']}-{d['severity']} {d['message']}" for d in r.diagnostics]
    lines += [f"  evidence: {run.output}"]
    return "\n".join(lines)


def exit_code(run: Run, max_rc: int = 4) -> int:
    r = run.result
    if not r.completed() or r.not_executed or r.runtime_errors:
        return FAILED
    return OK if (r.max_rc or 0) <= max_rc else RC_HIGH


def guarded(action: Callable[[], int]) -> int:
    """Run a CLI action; map a missing local file, an unreachable mainframe and job timeouts to exit codes."""
    try:
        return action()
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return USAGE
    except (OSError, lock.LockTimeout) as e:
        print(f"mainframe unreachable: {e}", file=sys.stderr)
        return INFRA
    except JobTimeout as e:
        print(f"timeout: {e}", file=sys.stderr)
        return TIMEOUT


def run_and_report(jcl: str, timeout: float, max_rc: int = 4, binary: bytes | None = None) -> int:
    """Submit, wait, print the verified result; map failures to exit codes (shared by CLIs)."""
    try:
        run = submit_and_wait(jcl, timeout, binary)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return USAGE
    except (OSError, lock.LockTimeout) as e:
        print(f"mainframe unreachable: {e}", file=sys.stderr)
        return INFRA
    except JobTimeout as e:
        print(f"timeout: {e}", file=sys.stderr)
        return TIMEOUT
    print(describe(run))
    return exit_code(run, max_rc)
