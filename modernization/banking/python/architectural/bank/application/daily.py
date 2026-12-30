"""The daily cycle: BKVAL, BKBKUP (open the day), BKPOST, BKINT, BKCOMIT and BKREST (restart)."""
import re
from decimal import Decimal

from ..domain import policies
from ..domain.calendar import BusinessDate
from ..domain.model import INTEREST_SEQ, Account, Controls, DayState, Movement, Request
from ..domain.money import ZERO
from ..reporting.report import Report, pad
from .common import Abend, Job, Outcome, refused

RECORDS_PER_TRACK = 190  # history capacity emulation of SPACE=(TRK,(p,s)), see CONTRACT.md
MAIN_KIND = {"DEP": "DEP", "WDL": "WDL", "XFR": "XFO"}


def begin_stage(job: Job, stage: str) -> None:
    """Record the stage on its own, so that it stays when the job abends (BR-O05)."""
    end_stage(job, stage)
    job.store.commit()


def end_stage(job: Job, stage: str) -> None:
    """A new stage forgets the checks of the day (BR-O06)."""
    job.store.save_day_state(DayState(job.store.day_state().last_completed, job.date, stage))


def card(line: str) -> str:
    return line[:80].ljust(80)


def validate(job: Job) -> Outcome:
    state, date = job.store.day_state(), job.date
    reason = ("INVALID BUSINESS DATE" if not BusinessDate(date).valid
              else policies.day_refusal("VALIDATE", date, state))
    if reason:
        rep = Report().line("BKVAL REFUSED: ", reason)
        rep.line("DATE ", pad(date, 8), " LAST COMPLETED ", pad(state.last_completed, 8), " IN PROGRESS ",
                 pad(state.in_progress, 8))
        return Outcome(rc=16, report=rep)
    requests = [Request(card(c), n) for n, c in enumerate(job.files.get("TRANSACTIONS", []), 1)]
    policies.validate(requests, date)
    valid = [r for r in requests if not r.reason]
    rejected = [r for r in requests if r.reason]
    amount = sum((r.amount for r in valid), ZERO)
    job.store.save_requests("valid", valid)
    job.store.save_requests("rejected", rejected)
    job.store.save_controls(Controls("BKVAL", date, [len(requests), len(valid), len(rejected), 0], [amount, ZERO]))
    rep = Report().line("BKVAL VALIDATION  BUSINESS DATE ", pad(date, 8))
    rep.count("RECORDS READ", len(requests)).count("VALID", len(valid)).count("REJECTED", len(rejected))
    return Outcome(report=rep.amount("VALID AMOUNT", amount))


def open_day(job: Job) -> Outcome:
    """Back up both masters (the restart point) and record the day as in progress."""
    s, state, validation = job.store, job.store.day_state(), job.store.controls("BKVAL")
    reason = policies.day_refusal("BACKUP", job.date, state)
    if not reason and (validation is None or validation.date != job.date):
        reason = "LAST GOOD VALIDATION IS NOT OF THIS DATE"
    if reason:
        return refused("BACKUP", job.date, reason, state, ["BACKUP", "OPEN"])
    s.add_generation("account-backups", list(s.accounts().values()))
    s.add_generation("customer-backups", list(s.customers().values()))
    s.save_day_state(DayState(state.last_completed, job.date, "OPENED"))
    return Outcome(log=[f"BKCTL OPEN {job.date} OK"])


def capacity(space: str) -> int:
    m = re.fullmatch(r"\(TRK,\((\d+),(\d+)\)\)", space)
    return (int(m[1]) + 15 * int(m[2])) * RECORDS_PER_TRACK


class Ledger:
    """Posts requests to the accounts and keeps the day's movements and totals (BR-P01..P06)."""

    def __init__(self, accounts: dict[str, Account], date: str, capacity: int):
        self.accounts, self.date, self.capacity = accounts, date, capacity
        self.movements: list[Movement] = []
        self.rejected: list[Request] = []
        self.posted = self.fees = 0
        self.credits = self.debits = ZERO

    def record(self, r: Request, a: Account, kind: str, amount: Decimal, leg: str) -> None:
        if len(self.movements) == self.capacity:
            raise Abend("POST:SD37", "DONE")
        self.movements.append(Movement(self.date, a.no, r.seq, kind, amount, a.balance, r.id, r.text, leg))
        if amount > 0:
            self.credits += amount
        else:
            self.debits -= amount

    def post(self, r: Request) -> None:
        main = self.accounts.get(r.account)
        to = self.accounts.get(r.to_account) if r.type == "XFR" else None
        r.reason = policies.posting_refusal(r, main, to)
        if r.reason:
            self.rejected.append(r)
            return
        self.posted += 1
        before = main.balance
        amount = r.amount if r.type == "DEP" else -r.amount
        main.move(amount, self.date)
        self.record(r, main, MAIN_KIND[r.type], amount, "1")
        if r.type != "DEP":
            self.charge_fee(r, main, before)
        if r.type == "XFR":
            to.move(r.amount, self.date)
            self.record(r, to, "XFI", r.amount, "2")

    def charge_fee(self, r: Request, a: Account, before: Decimal) -> None:
        fee = policies.overdraft_fee(a, before, self.date)
        if fee:
            self.fees += 1
            a.balance -= fee
            a.fee_date = self.date
            self.record(r, a, "FEE", -fee, "3")


def post(job: Job) -> Outcome:
    s, state = job.store, job.store.day_state()
    reason = policies.day_refusal("POST", job.date, state)
    if reason:
        return refused("POST", job.date, reason, state, ["CLEAN", "POST", "DONE"])
    begin_stage(job, "POSTING")
    ledger = Ledger(s.accounts(), job.date, capacity(job.settings.get("HISTSPC", "(TRK,(30,30))")))
    for r in s.requests("valid"):
        ledger.post(r)                      # an Abend leaves only the stage changed (unit of work)
    s.save_accounts(ledger.accounts)
    s.save_day_history(ledger.movements)
    s.save_requests("posting-rejected", ledger.rejected)
    s.save_controls(Controls("BKPOST", job.date, [ledger.posted, len(ledger.rejected), len(ledger.movements),
                                                   ledger.fees], [ledger.credits, ledger.debits]))
    end_stage(job, "POSTED")
    rep = Report().line("BKPOST POSTING    BUSINESS DATE ", pad(job.date, 8))
    rep.count("POSTED", ledger.posted).count("REJECTED", len(ledger.rejected))
    rep.count("HISTORY RECORDS", len(ledger.movements)).count("OVERDRAFT FEES", ledger.fees)
    return Outcome(report=rep.amount("CREDITS", ledger.credits).amount("DEBITS", ledger.debits))


def interest_movements(a: Account, date: str, credit: Decimal, debit: Decimal) -> list[Movement]:
    out = []
    if credit:
        out.append(Movement(date, a.no, INTEREST_SEQ, "INT", credit, a.balance + debit, "INTEREST",
                            "CREDIT INTEREST", "1"))
    if debit:
        out.append(Movement(date, a.no, INTEREST_SEQ, "ODI", -debit, a.balance, "INTEREST",
                            "OVERDRAFT INTEREST", "2"))
    if out:
        a.last_activity = date
    return out


def accrue_interest(job: Job) -> Outcome:
    s, state, day = job.store, job.store.day_state(), BusinessDate(job.date)
    reason = policies.day_refusal("INTEREST", job.date, state)
    if reason:
        return refused("INTEREST", job.date, reason, state, ["CLEAN", "INT", "DONE"])
    begin_stage(job, "INTEREST")
    s.delete_controls("BKINT")
    if not day.valid:
        return Outcome(rc=16, report=Report().line("BKINT REFUSED: INVALID BUSINESS DATE"), skipped=["DONE"])
    accounts, movements, accrued = s.accounts(), [], 0
    credits = debits = remainders = ZERO
    for a in accounts.values():
        if not a.active:
            continue
        accrued += a.accrue()
        if day.month_end:
            credit, debit, remainder = a.capitalise()
            credits, debits, remainders = credits + credit, debits + debit, remainders + remainder
            movements += interest_movements(a, job.date, credit, debit)
    s.save_accounts(accounts)
    s.save_day_history(s.day_history() + movements)
    s.save_controls(Controls("BKINT", job.date, [len(accounts), accrued, len(movements), 0], [credits, debits],
                             remainders))
    end_stage(job, "INTDONE")
    rep = Report().line("BKINT INTEREST    BUSINESS DATE ", pad(job.date, 8), "  MONTH END ",
                        "Y" if day.month_end else "N")
    rep.count("ACCOUNTS READ", len(accounts)).count("ACCRUED", accrued).count("HISTORY RECORDS", len(movements))
    rep.amount("CREDIT INTEREST", credits).amount("DEBIT INTEREST", debits)
    return Outcome(report=rep.remainder("DISCARDED SUB-CENT", remainders))


def commit(job: Job) -> Outcome:
    s, state = job.store, job.store.day_state()
    reason = policies.day_refusal("COMMIT", job.date, state)
    if reason:
        return refused("COMMIT", job.date, reason, state, ["COMMIT"])
    history = s.day_history()
    if len(history) > capacity(job.settings.get("COMTSPC", "(TRK,(30,30))")):
        raise Abend("COMMIT:SD37")
    s.add_generation("history", history)
    s.save_day_state(DayState(last_completed=job.date))
    return Outcome(log=[f"BKCOMIT {job.date} HISTORY RECORDS {len(history):07d}"])


def restart(job: Job) -> Outcome:
    s, state = job.store, job.store.day_state()
    reason = policies.day_refusal("RESTART", job.date, state)
    if reason:
        return refused("RESTART", job.date, reason, state, ["RESTORE", "REOPEN"])
    begin_stage(job, "RESTORE")
    accounts, customers = s.newest_backup()
    s.save_accounts(s.accounts() | {a.no: a for a in accounts})
    s.save_customers(s.customers() | {c.id: c for c in customers})
    end_stage(job, "OPENED")
    return Outcome()
