"""Month end: BKSTM account statements (BR-S01) with the closing-balance check (BR-S02)."""
from dataclasses import replace

from ..domain import collation, policies
from ..domain.model import Account, Customer, Movement
from ..domain.money import ZERO
from ..infrastructure.datastore import DataStore
from ..reporting.picture import edit
from ..reporting.report import Report, pad
from .common import Job, Outcome, refused

BALANCE = "-Z,ZZZ,ZZZ,ZZ9.99"


def month_movements(store: DataStore, month: str) -> dict[str, list[Movement]]:
    """Committed history plus today's, for one month, per account in statement order."""
    every = store.history() + store.day_history()
    chosen = sorted((m for m in every if m.date[:6] == month),
                    key=lambda m: (collation.key(m.account), collation.key(m.date), m.seq, m.leg))
    out: dict[str, list[Movement]] = {}
    for m in chosen:
        out.setdefault(m.account, []).append(m)
    return out


class Statement:
    def __init__(self, account: Account, customer: Customer | None, movements: list[Movement]):
        self.account, self.movements = account, movements
        self.customer = customer or Customer(account.customer, "", "*** CUSTOMER NOT FOUND")
        self.closing = account.statement_opening + sum((m.amount for m in movements), ZERO)

    @property
    def agrees(self) -> bool:
        return self.closing == self.account.balance

    def render(self, rep: Report) -> None:
        a, c = self.account, self.customer
        rep.line("STATEMENT ACCOUNT ", a.no, " CUSTOMER ", a.customer)
        for text in [c.name, *c.address]:
            rep.line("    ", pad(text, 30))
        running = a.statement_opening
        rep.line(pad("OPENING BALANCE", 74), edit(running, BALANCE))
        for m in self.movements:
            running += m.amount
            rep.line(m.date, " ", f"{m.seq:06d}", " ", m.kind, " ", pad(m.reference, 12), " ", pad(m.text, 24), " ",
                     edit(m.amount, "-ZZZ,ZZZ,ZZ9.99"), " ", edit(running, BALANCE))
        rep.line(pad("CLOSING BALANCE", 74), edit(running, BALANCE))
        if not self.agrees:
            rep.line("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", edit(a.balance, BALANCE))
        rep.line("")


def statements(job: Job) -> Outcome:
    s, month, state = job.store, job.date[:6], job.store.day_state()
    reason = policies.day_refusal("STATEMNT", job.date, state)
    if reason:
        return refused("STATEMNT", job.date, reason, state, ["INITW", "SORT", "STM", "DONE"])
    s.save_day_state(replace(state, statements="S"))
    s.commit()                              # stays when the job stops: only BKREST goes on (BR-O06)
    accounts, customers = s.accounts(), s.customers()
    by_account = month_movements(s, month)
    rep, count, all_agree = Report().line("BKSTM STATEMENTS  PERIOD ", month), 0, True
    for a in accounts.values():
        movements = by_account.get(a.no, [])
        if not movements and a.balance == 0:
            continue
        st = Statement(a, customers.get(a.customer), movements)
        st.render(rep)
        count += 1
        all_agree &= st.agrees
        a.statement_opening = st.closing
    s.save_accounts(accounts)
    rep.count("STATEMENTS", count)
    rep.check("BR-S02 CLOSING = MASTER", all_agree)
    if not all_agree:
        return Outcome(rc=8, report=rep, skipped=["DONE"])
    s.save_day_state(replace(state, statements="Y"))
    return Outcome(report=rep)
