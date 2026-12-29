"""Listings: BKDUMP (masters) and BKHLIST (history)."""
import re

from ..domain.model import Movement
from ..infrastructure.datastore import DataStore
from ..reporting.picture import edit
from ..reporting.report import Report, pad
from .common import Job, Outcome


def dump(store: DataStore) -> Report:
    rep = Report()
    for a in store.accounts().values():
        rep.line(a.no, " ", a.customer, " ", a.type, a.status, " ", edit(a.balance, "+9(11).99"), " ",
                 edit(a.overdraft_limit, "9(7).99"), " ", edit(a.credit_rate, ".9(5)"), " ",
                 edit(a.overdraft_rate, ".9(5)"), " ", pad(a.last_activity, 8), " ", a.fee_date)
        rep.line(a.no, " ACR ", edit(a.accrued_credit, "+9(9).9(6)"), " ", edit(a.accrued_debit, "+9(9).9(6)"), " ",
                 edit(a.statement_opening, "+9(11).99"))
    for c in store.customers().values():
        rep.line(c.id, " ", c.status, " ", c.name)
        for line in c.address:
            rep.line(c.id, "   ", line)
    return rep


def dump_masters(job: Job) -> Outcome:
    return Outcome(report=dump(job.store))


def history_line(m: Movement) -> str:
    return " ".join([m.date, f"{m.seq:06d}", m.leg, m.account, m.kind, edit(m.amount, "+9(9).99"),
                     edit(m.balance, "+9(11).99"), pad(m.reference, 12), m.text])


def list_history(job: Job) -> Outcome:
    which = job.settings["HIST"]
    if which == "WORK.HIST":
        movements = job.store.day_history()
    else:
        m = re.fullmatch(r"HIST\((0|-\d+)\)", which)
        movements = job.store.history(int(m[1]) if m else None)
    rep = Report()
    for mv in movements:
        rep.line(history_line(mv))
    return Outcome(report=rep)
