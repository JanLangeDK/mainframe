"""Contract adapter (modernization/banking/CONTRACT.md): one legacy job name -> one use case."""
import argparse
import sys
from pathlib import Path

from .application import control, daily, listings, setup, statements
from .application.common import Abend, Job, Outcome
from .infrastructure.datastore import DataStore

USE_CASES = {
    "BKINIT": setup.initialise, "BKLOADM": setup.load_masters, "BKVAL": daily.validate, "BKBKUP": daily.open_day,
    "BKPOST": daily.post, "BKINT": daily.accrue_interest, "BKREC": control.reconcile, "BKSTM": statements.statements,
    "BKEXC": control.exceptions, "BKCOMIT": daily.commit, "BKREST": daily.restart, "BKDUMP": listings.dump_masters,
    "BKHLIST": listings.list_history, "BKFIXV": setup.replace_valid,
}


def pairs(items: list[str]) -> dict[str, str]:
    return dict(x.split("=", 1) for x in items)


def cards(path: str) -> list[str]:
    p = Path(path)
    return p.read_text().splitlines() if p.exists() else []


def run(name: str, job: Job) -> Outcome:
    """Run a use case as one unit of work: kept when it ends (any RC), discarded when it abends
    (except the stage a job committed before its work, BR-O05)."""
    try:
        outcome = USE_CASES[name](job)
    except Abend as e:
        code, *skipped = e.args
        return Outcome(abends=[code], skipped=skipped)
    job.store.commit()
    return outcome


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", choices=sorted(USE_CASES))
    ap.add_argument("--data", required=True)
    ap.add_argument("--date", default="")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--file", action="append", default=[])
    a = ap.parse_args()
    files = {k: cards(v) for k, v in pairs(a.file).items()}
    out = run(a.job, Job(DataStore(Path(a.data)), a.date, pairs(a.set), files))
    for line in out.log:
        print(line, file=sys.stderr)
    for code in out.abends:
        print(f"ABEND {code}", file=sys.stderr)
    for step in out.skipped:
        print(f"NOT EXECUTED {step}", file=sys.stderr)
    if out.report.lines:
        sys.stdout.write("\n".join(out.report.lines) + "\n")
    return out.rc
