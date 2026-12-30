"""The submission with an unknown outcome (docs/RUNBOOK.md, "Job with unknown outcome"). While there is one, nothing else is submitted.

Usage: uv run scripts/inflight.py                       show it and what MVS says about it (settles nothing)
       uv run scripts/inflight.py resolve               finished: save its output as evidence, allow submissions again
                                                        (--confirm: also without its report, if that will never print)
       uv run scripts/inflight.py discard --confirm     it will never print (never read by JES2, or purged by the operator).
                                                        Only after checking on the console that it is not in the
                                                        system and, if MVS was restarted since, that the data is unchanged
Exit:  0 none, or resolved with RC <= 4 | 1, 2 resolved, but the job failed | 3 still unknown | 5 refused
"""
import argparse
import sys

from mflib import inflight, jobs, lock, parse


def show(record: dict, job) -> None:
    number = record["number"] or "unknown (not proof that MVS did not get it)"
    print(f"{record['job']}  JES2 job {number}  submitted {record['started']}  operation {record['id']}")
    if inflight.restarted(record):
        print("  MVS WAS RESTARTED SINCE: the job may have run to its end and its output is lost. Check the data it changes\n"
              "  (dataset, control record, reports) before you discard this record or run the job again.")
    if job:
        print("  finished on MVS: uv run scripts/inflight.py resolve")
    else:
        query = f"/$DJ{record['number']}" if record["number"] else "/$DN"
        print(f"  no complete output yet. Queued or running? uv run scripts/console.py '{query}' and '/d a,l'\n"
              "  Do not submit it again. When it has finished: uv run scripts/inflight.py resolve")


def resolve(record: dict, job, confirm: bool) -> int:
    if not job:
        show(record, job)
        return jobs.TIMEOUT
    report_missing = record["report"] and job.report is None and parse.parse(job.text).report_due()
    if report_missing and not confirm:
        print("report (SYSOUT=Z) not on PRINTER2 yet: try again; if it will never print: resolve --confirm", file=sys.stderr)
        return jobs.TIMEOUT
    run = jobs.save(job)
    inflight.close(record | {"number": job.number, "evidence": run.output.name}, "RESOLVED")
    print(jobs.describe(run))
    return jobs.FAILED if report_missing else jobs.exit_code(run)


def discard(record: dict, job, confirm: bool) -> int:
    if job:
        print("refused: the job has finished; use resolve", file=sys.stderr)
        return jobs.USAGE
    show(record, job)
    if not confirm:
        print("refused: discard needs --confirm after checking that the job is not in the system", file=sys.stderr)
        return jobs.USAGE
    inflight.close(record, "DISCARDED")
    print(f"discarded {record['job']} (operation {record['id']}); submissions are allowed again")
    return jobs.OK


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="show", choices=["show", "resolve", "discard"])
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    with lock.mainframe_lock(timeout=5):
        record = inflight.load()
        if record is None:
            print("no submission with unknown outcome")
            return jobs.OK
        job = inflight.reconcile(record)
        if a.action == "resolve":
            return resolve(record, job, a.confirm)
        if a.action == "discard":
            return discard(record, job, a.confirm)
        show(record, job)
        return jobs.TIMEOUT


if __name__ == "__main__":
    sys.exit(jobs.guarded(main))
