"""The one submission whose outcome is not known yet, kept on disk so that nothing can be submitted on top of it.

Written before the deck is sent, removed when the output is saved. A timeout, a crash or Ctrl-C leaves it behind: the job may
still be queued, running or finished. It is then resolved from what MVS wrote (scripts/inflight.py), never by a retry.
"""
import json
import time
import uuid

from . import config, spool

FILE = config.LOCK_DIR / "inflight.json"  # per MVS: each staging copy has its own lock directory
STREAMS = {"hardcopy": config.HARDCOPY, "printer1": config.PRINTER1, "printer2": config.PRINTER2}


def load() -> dict | None:
    return json.loads(FILE.read_text()) if FILE.exists() else None


def write(record: dict) -> None:
    """Replace the file in one step: a crash leaves the old or the new record, never half of one."""
    FILE.parent.mkdir(parents=True, exist_ok=True)
    new = FILE.with_suffix(".new")
    new.write_text(json.dumps(record, indent=2) + "\n")
    new.replace(FILE)


def begin(name: str, wants_report: bool) -> dict:
    record = {"id": uuid.uuid4().hex[:12], "job": name, "number": None, "state": "SUBMITTING", "report": wants_report,
              "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "ipl": ipl_mark(),
              "offsets": {stream: spool.size(path) for stream, path in STREAMS.items()}}
    write(record)
    return record


def identified(record: dict, number: int) -> None:
    record |= {"number": number, "state": "QUEUED"}
    write(record)


def ipl_mark() -> str:
    """Start of the hardcopy log: it and both printer files are emptied at every IPL, so old offsets then mean nothing."""
    return spool.read_from(config.HARDCOPY, 0)[:300].decode("latin-1") if config.HARDCOPY.exists() else ""


def restarted(record: dict) -> bool:
    """MVS was started again after this submission, so output printed before that is gone."""
    return record["ipl"] != ipl_mark()


def close(record: dict, outcome: str) -> None:
    """Keep the record with its outcome as evidence and allow submissions again."""
    out = config.RESULTS / "inflight" / f"{record['started'].replace(':', '')}-{record['job']}-{record['id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record | {"state": outcome, "closed": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=2) + "\n")
    clear()


def clear() -> None:
    FILE.unlink()


def reconcile(record: dict) -> spool.Job | None:
    """Look once at what MVS wrote since the submission. Returns the finished job, or None (its number is kept if found)."""
    same_ipl = not restarted(record)
    offsets = record["offsets"] if same_ipl else dict.fromkeys(STREAMS, 0)
    name = record["job"]
    if record["number"] is None and (number := spool.find_number(name, offsets["hardcopy"])):
        identified(record, number)
    if record["number"] is None and same_ipl:
        return None
    # Nothing was submitted since, so after an IPL a job of this name is this one, even if its number was never seen.
    job = spool.find_job(spool.normalize(spool.read_from(config.PRINTER1, offsets["printer1"])), name, record["number"])
    if job and record["report"]:
        job.report = spool.find_report(spool.read_from(config.PRINTER2, offsets["printer2"]), name, job.number)
    return job
