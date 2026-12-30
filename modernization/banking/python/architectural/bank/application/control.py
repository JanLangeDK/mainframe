"""End-of-day control: BKREC (reconciliation, BR-R01..R06) and BKEXC (exceptions report, BR-E01)."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import groupby

from ..domain import collation, policies
from ..domain.audit import Findings, audit
from ..domain.model import Controls, Movement
from ..domain.money import ZERO
from ..reporting.report import Report, pad
from .common import Job, Outcome, record_check


@dataclass(frozen=True)
class Flow:
    """Count and money totals of a set of movements."""
    count: int
    credits: Decimal
    debits: Decimal

    @classmethod
    def of(cls, movements: list[Movement]) -> "Flow":
        return cls(len(movements), sum((m.amount for m in movements if m.amount > 0), ZERO),
                   sum((-m.amount for m in movements if m.amount <= 0), ZERO))

    def matches(self, c: Controls) -> bool:
        return (c.counts[2], *c.amounts) == (self.count, self.credits, self.debits)


NO_CONTROLS = Controls("", "", [0, 0, 0, 0], [ZERO, ZERO])


def print_findings(rep: Report, found: Findings) -> None:
    """BR-R05 and BR-R06, printed only when they fail: number of errors and the first one."""
    if found.accounts:
        a = found.accounts[0]
        rep.check("BR-R05 ACCOUNTS", False).errors("  ACCOUNTS IN ERROR", len(found.accounts))
        note = "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" if a.expected == a.found else ""
        rep.line("  FIRST: ACCOUNT ", a.account, note)
        rep.amount("  EXPECTED BALANCE", a.expected).amount("  BALANCE FOUND", a.found)
    if found.movements:
        m = found.movements[0]
        rep.check("BR-R06 TRANSACTIONS", False).errors("  MOVEMENTS IN ERROR", len(found.movements))
        rep.line("  FIRST: ", pad(m.kind, 8), " ACCOUNT ", m.account, f" SEQ {m.seq:06d} ID ", m.reference)


def reconcile(job: Job) -> Outcome:
    s, date, out = job.store, job.date, Outcome()
    record_check(job, out, "RECON", reconciled="")
    if out.rc:
        out.skipped = ["EXPECT", "EMPTY", "EMPTY2", "SORTEXP", "SORTHIS", "DETAIL", "REC", "DONE"]
        return out
    backup_accounts, _ = s.newest_backup()
    before = sum((a.balance for a in backup_accounts), ZERO)
    masters = s.accounts()
    after = sum((a.balance for a in masters.values()), ZERO)
    day = s.day_history()
    posting = Flow.of([m for m in day if not m.is_interest])
    interest = Flow.of([m for m in day if m.is_interest])
    val, post, intr = (s.controls(j) or NO_CONTROLS for j in ("BKVAL", "BKPOST", "BKINT"))
    checks = {
        "BR-R01 BALANCES": after == before + posting.credits + interest.credits - posting.debits - interest.debits,
        "BR-R02 RECORD COUNTS": val.counts[0] == val.counts[1] + val.counts[2]
        and val.counts[1] == post.counts[0] + post.counts[1],
        "BR-R03 CONTROL TOTALS": val.date == post.date == intr.date == date
        and posting.matches(post) and interest.matches(intr),
    }
    rep = out.report.line("BKREC RECONCILE   BUSINESS DATE ", pad(date, 8))
    rep.amount("BALANCES BEFORE", before).amount("CREDITS", posting.credits + interest.credits)
    rep.amount("DEBITS", posting.debits + interest.debits).amount("BALANCES AFTER", after)
    for label, ok in checks.items():
        rep.check(label, ok)
    rep.remainder("BR-R04 DISCARDED", intr.remainder)
    found = audit(date, backup_accounts, masters, s.requests("valid"), s.requests("posting-rejected"), day)
    print_findings(rep, found)
    if all(checks.values()) and found.clean:
        record_check(job, out, "RECONOK", reconciled="Y")
    else:
        out.rc, out.skipped = 8, ["DONE"]
    return out


def exceptions(job: Job) -> Outcome:
    s = job.store
    rejects = sorted(s.requests("rejected") + s.requests("posting-rejected"),
                     key=lambda r: (collation.key(r.reason), collation.key(r.id), r.seq))
    rep = Report().line("BKEXC EXCEPTIONS  BUSINESS DATE ", pad(job.date, 8))
    for reason, group in groupby(rejects, key=lambda r: r.reason):
        group, text = list(group), pad(policies.reason_text(reason), 25)
        for r in group:
            rep.line(reason, " ", text, " ", f"{r.seq:06d}", " ", r.card)
        rep.count(f"TOTAL {reason} {text}", len(group), width=35)
    out = Outcome(report=rep.count("TOTAL EXCEPTIONS", len(rejects), width=35))
    record_check(job, out, "EXCEPTOK", exceptions="Y")
    return out
