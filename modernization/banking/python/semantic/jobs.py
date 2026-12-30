"""The batch jobs: same inputs, datasets, reports and return codes as the legacy JCL jobs (CONTRACT.md)."""
import re
from dataclasses import dataclass, field, replace
from decimal import Decimal
from itertools import groupby
from pathlib import Path

import report as r
import rules
from detail import Findings, check_details
from domain import Account, Control, Customer, Entry, SysCtl, Transaction, card, ebcdic, numeric
from store import Store

RECORDS_PER_TRACK = 190  # history space emulation (CONTRACT.md)


class Abend(Exception):
    """A step ended abnormally (e.g. out of space)."""


@dataclass
class Result:
    rc: int = 0
    lines: list[str] = field(default_factory=list)
    abends: list[str] = field(default_factory=list)
    not_executed: list[str] = field(default_factory=list)
    log: list[str] = field(default_factory=list)


def cards(path: str | None) -> list[str]:
    return [card(x) for x in Path(path).read_text().splitlines()] if path else []


def refused(function: str, date: str, ctl: SysCtl, reason: str, skipped: list[str]) -> Result:
    log = [f"BKCTL {function} {date} REFUSED: {reason}", f"BKCTL LAST COMPLETED {ctl.last} IN PROGRESS {ctl.open} {ctl.stage}"]
    return Result(rc=16, not_executed=skipped, log=log)


def record_stage(store: Store, ctl: SysCtl, stage: str) -> None:
    """A new stage forgets the checks of the day (BR-O06)."""
    store.write("sysctl", SysCtl(ctl.last, ctl.open, stage))


def record_check(store: Store, res: Result, function: str, date: str, **mark: str) -> None:
    """Record a report's mark (BR-O06); outside the day in progress after interest it is only logged."""
    ctl = store.sysctl()
    reason = rules.operations_refusal(function, date, ctl)
    if reason == rules.NO_SYSCTL:
        res.rc = 16
        res.log += refused(function, date, ctl, reason, []).log
    elif reason:
        res.log.append(f"BKCTL {function} {date} NOT RECORDED: {reason}")
    else:
        store.write("sysctl", replace(ctl, **mark))


# ---------- setup ----------

def bkinit(store: Store, date: str, sets: dict, files: dict) -> Result:
    for group in ("hist", "acctbk", "custbk"):
        store.write(f"gdg-{group}", [])
    store.add_generation("hist", [])  # day 0
    store.write("sysctl", SysCtl(last="00000000"))
    store.write("valid", [])
    store.write("valrej", [])
    store.delete("valctl")
    return Result()


def load_account(c: str) -> Account | None:
    """ACCTLOAD card -> account, None when a money field is not numeric."""
    fields = [c[21:34], c[34:43], c[43:48], c[48:53], c[53:62], c[62:71]]
    if not all(numeric(f) for f in fields):
        return None
    bal, od, cr, odr, acr, adr = (Decimal(f) for f in fields)
    balance = -bal / 100 if c[20] == "-" else bal / 100
    return Account(c[0:10], c[10:18], c[18], c[19], balance, od / 100, cr / 100000, odr / 100000,
                   acr / 1000000, adr / 1000000, balance, c[71:79].rstrip())


def load_customers(lines: list[str], res: Result) -> dict[str, Customer]:
    customers, current, prev = {}, None, ""
    for c in sorted(lines, key=lambda x: (ebcdic(x[1:9]), ebcdic(x[0]), ebcdic(x[9]))):
        if c[0] == "1":
            if ebcdic(c[1:9]) <= ebcdic(prev) and prev:
                res.log.append(f"BKLOAD CUSTOMER OUT OF SEQUENCE {c[1:9]}")
                res.rc = 12
            current = customers[c[1:9]] = Customer(c[1:9], c[9], c[10:40].rstrip())
            prev = c[1:9]
        elif c[0] == "2" and c[1:9] == prev and c[9] in "123":
            current.address[int(c[9]) - 1] = c[10:40].rstrip()
        else:
            res.log.append(f"BKLOAD BAD CUSTOMER CARD {c[0:9]}")
            res.rc = 12
    return customers


def bkloadm(store: Store, date: str, sets: dict, files: dict) -> Result:
    res, accounts, prev = Result(), {}, ""
    record_check(store, res, "RELOAD", date, reconciled="")  # new masters were never reconciled
    if res.rc:
        res.not_executed = ["SRTACC", "SRTCUS", "LOAD", "DEFINE", "DUMP"]
        return res
    for c in sorted(cards(files.get("ACCOUNTS")), key=lambda x: ebcdic(x[0:10])):
        a = load_account(c)
        if prev and ebcdic(c[0:10]) <= ebcdic(prev):
            res.log.append(f"BKLOAD ACCOUNT OUT OF SEQUENCE {c[0:10]}")
            res.rc = 12
        elif a is None:
            res.log.append(f"BKLOAD ACCOUNT NOT NUMERIC {c[0:10]}")
            res.rc = 12
        else:
            accounts[a.no] = a
        prev = c[0:10]
    customers = load_customers(cards(files.get("CUSTOMERS")), res)
    if res.rc:
        res.not_executed = ["DEFINE", "DUMP"]
        return res
    store.save_accounts(accounts)
    store.save_customers(customers)
    res.lines = dump_lines(store)
    return res


# ---------- daily chain ----------

def bkval(store: Store, date: str, sets: dict, files: dict) -> Result:
    res, ctl = Result(), store.sysctl()
    valid_date, _ = rules.business_date(date)
    reason = "INVALID BUSINESS DATE" if not valid_date else rules.operations_refusal("VALIDATE", date, ctl)
    if reason:
        res.rc = 16
        res.lines = [r.line("BKVAL REFUSED: ", reason),
                     r.line("DATE ", r.text(date, 8), " LAST COMPLETED ", r.text(ctl.last, 8), " IN PROGRESS ",
                            r.text(ctl.open, 8))]
        return res
    trans = [Transaction(c, n) for n, c in enumerate(cards(files.get("TRANSACTIONS")), 1)]
    rules.mark_duplicates(trans)
    for t in trans:
        t.reason = rules.validation_reason(t, date) or ("V08" if t.dup else "")
    valid = [t for t in trans if not t.reason]
    rejects = [t for t in trans if t.reason]
    amount = sum((t.amount for t in valid), Decimal(0))
    store.write("valid", valid)
    store.write("valrej", rejects)
    store.write("valctl", Control("BKVAL", date, [len(trans), len(valid), len(rejects), 0], [amount, Decimal(0)]))
    res.lines = [r.line("BKVAL VALIDATION  BUSINESS DATE ", r.text(date, 8)),
                 r.labelled_count("RECORDS READ", len(trans)), r.labelled_count("VALID", len(valid)),
                 r.labelled_count("REJECTED", len(rejects)), r.labelled_amount("VALID AMOUNT", amount)]
    return res


def bkbkup(store: Store, date: str, sets: dict, files: dict) -> Result:
    ctl, validation = store.sysctl(), store.control("valctl")
    reason = rules.operations_refusal("BACKUP", date, ctl)
    if not reason and (validation is None or validation.date != date):
        reason = "LAST GOOD VALIDATION IS NOT OF THIS DATE"
    if reason:
        return refused("BACKUP", date, ctl, reason, ["BACKUP", "OPEN"])
    store.add_generation("acctbk", list(store.accounts().values()))
    store.add_generation("custbk", list(store.customers().values()))
    ctl.open = date
    record_stage(store, ctl, "OPENED")
    return Result(log=[f"BKCTL OPEN {date} OK"])


def history_capacity(space: str) -> int:
    """Records a history dataset can hold for SPACE=(TRK,(primary,secondary)): 15 secondary extents at most."""
    m = re.fullmatch(r"\(TRK,\((\d+),(\d+)\)\)", space)
    return (int(m[1]) + 15 * int(m[2])) * RECORDS_PER_TRACK


class Posting:
    """BR-P01..P06 over the day's valid transactions, in input order."""

    def __init__(self, accounts: dict[str, Account], date: str, capacity: int):
        self.accounts, self.date, self.capacity = accounts, date, capacity
        self.history, self.rejects = [], []
        self.posted = self.fees = 0
        self.credits = self.debits = Decimal(0)

    def record(self, t: Transaction, a: Account, kind: str, amount: Decimal, leg: str) -> None:
        if len(self.history) == self.capacity:
            raise Abend("POST:SD37")
        self.history.append(Entry(self.date, a.no, t.seq, kind, amount, a.balance, t.id, t.text, leg))
        if amount > 0:
            self.credits += amount
        else:
            self.debits -= amount

    def post(self, t: Transaction) -> None:
        main, to = self.accounts.get(t.account), self.accounts.get(t.to_account) if t.type == "XFR" else None
        t.reason = rules.posting_reason(t, main, to)
        if t.reason:
            self.rejects.append(t)
            return
        self.posted += 1
        old = main.balance
        move = t.amount if t.type == "DEP" else -t.amount
        main.balance += move
        main.last_act = self.date
        self.record(t, main, {"DEP": "DEP", "WDL": "WDL", "XFR": "XFO"}[t.type], move, "1")
        fee = rules.overdraft_fee(main, old, self.date) if t.type != "DEP" else Decimal(0)
        if fee:
            self.fees += 1
            main.balance -= fee
            main.fee_date = self.date
            self.record(t, main, "FEE", -fee, "3")
        if t.type == "XFR":
            to.balance += t.amount
            to.last_act = self.date
            self.record(t, to, "XFI", t.amount, "2")


def bkpost(store: Store, date: str, sets: dict, files: dict) -> Result:
    res, ctl = Result(), store.sysctl()
    reason = rules.operations_refusal("POST", date, ctl)
    if reason:
        return refused("POST", date, ctl, reason, ["CLEAN", "POST", "DONE"])
    record_stage(store, ctl, "POSTING")
    store.delete("hist", "postrej", "postctl")
    p = Posting(store.accounts(), date, history_capacity(sets.get("HISTSPC", "(TRK,(30,30))")))
    try:
        for t in store.transactions("valid"):
            p.post(t)
    except Abend as e:
        store.write("hist", p.history)  # partial work files remain, as after an abend; masters unchanged
        store.write("postrej", p.rejects)
        res.abends.append(str(e))
        res.not_executed.append("DONE")
        return res
    store.save_accounts(p.accounts)
    store.write("hist", p.history)
    store.write("postrej", p.rejects)
    store.write("postctl", Control("BKPOST", date, [p.posted, len(p.rejects), len(p.history), p.fees],
                                   [p.credits, p.debits]))
    record_stage(store, ctl, "POSTED")
    res.lines = [r.line("BKPOST POSTING    BUSINESS DATE ", r.text(date, 8)),
                 r.labelled_count("POSTED", p.posted), r.labelled_count("REJECTED", len(p.rejects)),
                 r.labelled_count("HISTORY RECORDS", len(p.history)), r.labelled_count("OVERDRAFT FEES", p.fees),
                 r.labelled_amount("CREDITS", p.credits), r.labelled_amount("DEBITS", p.debits)]
    return res


def interest_entries(a: Account, date: str, credit: Decimal, debit: Decimal) -> list[Entry]:
    out = []
    if credit:
        out.append(Entry(date, a.no, 999999, "INT", credit, a.balance + debit, "INTEREST", "CREDIT INTEREST", "1"))
    if debit:
        out.append(Entry(date, a.no, 999999, "ODI", -debit, a.balance, "INTEREST", "OVERDRAFT INTEREST", "2"))
    if out:
        a.last_act = date
    return out


def bkint(store: Store, date: str, sets: dict, files: dict) -> Result:
    res, ctl = Result(), store.sysctl()
    reason = rules.operations_refusal("INTEREST", date, ctl)
    if reason:
        return refused("INTEREST", date, ctl, reason, ["CLEAN", "INT", "DONE"])
    record_stage(store, ctl, "INTEREST")
    store.delete("intctl")
    valid_date, month_end = rules.business_date(date)
    if not valid_date:
        res.rc, res.lines, res.not_executed = 16, ["BKINT REFUSED: INVALID BUSINESS DATE"], ["DONE"]
        return res
    accounts, entries, accrued = store.accounts(), [], 0
    credits = debits = remainders = Decimal(0)
    for a in accounts.values():
        credit, debit, remainder, did = rules.apply_interest(a, month_end)
        accrued += did
        credits, debits, remainders = credits + credit, debits + debit, remainders + remainder
        entries += interest_entries(a, date, credit, debit)
    store.save_accounts(accounts)
    store.write("hist", store.entries("hist") + entries)
    store.write("intctl", Control("BKINT", date, [len(accounts), accrued, len(entries), 0], [credits, debits],
                                  remainders))
    record_stage(store, ctl, "INTDONE")
    res.lines = [r.line("BKINT INTEREST    BUSINESS DATE ", r.text(date, 8), "  MONTH END ", "Y" if month_end else "N"),
                 r.labelled_count("ACCOUNTS READ", len(accounts)), r.labelled_count("ACCRUED", accrued),
                 r.labelled_count("HISTORY RECORDS", len(entries)),
                 r.labelled_amount("CREDIT INTEREST", credits), r.labelled_amount("DEBIT INTEREST", debits),
                 r.labelled_remainder("DISCARDED SUB-CENT", remainders)]
    return res


def history_totals(entries: list[Entry], interest: bool) -> tuple[int, Decimal, Decimal]:
    chosen = [e for e in entries if (e.seq == 999999) == interest]
    return (len(chosen), sum((e.amount for e in chosen if e.amount > 0), Decimal(0)),
            sum((-e.amount for e in chosen if e.amount <= 0), Decimal(0)))


def reconciliation_checks(date: str, before: Decimal, after: Decimal, hp: tuple, hi: tuple,
                          val: Control, post: Control, inte: Control) -> dict[str, bool]:
    """BR-R01..R03; hp/hi = (count, credits, debits) of posting and interest history."""
    return {
        "BR-R01 BALANCES": after == before + hp[1] + hi[1] - hp[2] - hi[2],
        "BR-R02 RECORD COUNTS": val.counts[0] == val.counts[1] + val.counts[2]
        and val.counts[1] == post.counts[0] + post.counts[1],
        "BR-R03 CONTROL TOTALS": val.date == date and post.date == date and inte.date == date
        and (post.counts[2], *post.amounts) == hp and (inte.counts[2], *inte.amounts) == hi,
    }


def detail_lines(found: Findings) -> list[str]:
    """BR-R05 and BR-R06, printed only when they fail: number of errors and the first one."""
    lines = []
    if found.accounts:
        no, expected, balance = found.accounts[0]
        note = "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING" if expected == balance else ""
        lines += [r.check("BR-R05 ACCOUNTS", False), r.error_count("  ACCOUNTS IN ERROR", len(found.accounts)),
                  r.line("  FIRST: ACCOUNT ", no, note), r.labelled_amount("  EXPECTED BALANCE", expected),
                  r.labelled_amount("  BALANCE FOUND", balance)]
    if found.movements:
        kind, no, seq, tran_id = found.movements[0]
        lines += [r.check("BR-R06 TRANSACTIONS", False), r.error_count("  MOVEMENTS IN ERROR", len(found.movements)),
                  r.line("  FIRST: ", r.text(kind, 8), " ACCOUNT ", no, " SEQ ", f"{seq:06d}", " ID ", tran_id)]
    return lines


def bkrec(store: Store, date: str, sets: dict, files: dict) -> Result:
    res = Result()
    record_check(store, res, "RECON", date, reconciled="")
    if res.rc:
        res.not_executed = ["EXPECT", "EMPTY", "EMPTY2", "SORTEXP", "SORTHIS", "DETAIL", "REC", "DONE"]
        return res
    backup, masters = store.newest_backup("acctbk", Account), store.accounts()
    before = sum((a.balance for a in backup), Decimal(0))
    after = sum((a.balance for a in masters.values()), Decimal(0))
    hist = store.entries("hist")
    hp, hi = history_totals(hist, False), history_totals(hist, True)
    empty = Control("", "", [0, 0, 0, 0], [Decimal(0), Decimal(0)])
    val, post, inte = (store.control(n) or empty for n in ("valctl", "postctl", "intctl"))
    checks = reconciliation_checks(date, before, after, hp, hi, val, post, inte)
    found = check_details(date, backup, masters, store.transactions("valid"), store.transactions("postrej"), hist)
    res.lines = [r.line("BKREC RECONCILE   BUSINESS DATE ", r.text(date, 8)),
                 r.labelled_amount("BALANCES BEFORE", before), r.labelled_amount("CREDITS", hp[1] + hi[1]),
                 r.labelled_amount("DEBITS", hp[2] + hi[2]), r.labelled_amount("BALANCES AFTER", after)]
    res.lines += [r.check(label, ok) for label, ok in checks.items()]
    res.lines += [r.labelled_remainder("BR-R04 DISCARDED", inte.remainder), *detail_lines(found)]
    if all(checks.values()) and not found.accounts and not found.movements:
        record_check(store, res, "RECONOK", date, reconciled="Y")
    else:
        res.rc, res.not_executed = 8, ["DONE"]
    return res


def statement(a: Account, customer: Customer | None, entries: list[Entry]) -> tuple[list[str], Decimal]:
    """BR-S01 lines for one account and the closing balance."""
    c = customer or Customer(a.cust, "", "*** CUSTOMER NOT FOUND")
    running = a.stmt_open
    out = [r.line("STATEMENT ACCOUNT ", a.no, " CUSTOMER ", a.cust), r.line("    ", r.text(c.name, 30))]
    out += [r.line("    ", r.text(x, 30)) for x in c.address]
    out.append(r.line(r.text("OPENING BALANCE", 74), r.signed(running, 17)))
    for e in entries:
        running += e.amount
        out.append(r.line(e.date, " ", f"{e.seq:06d}", " ", e.type, " ", r.text(e.tran_id, 12), " ",
                          r.text(e.text, 24), " ", r.signed(e.amount, 15), " ", r.signed(running, 17)))
    out.append(r.line(r.text("CLOSING BALANCE", 74), r.signed(running, 17)))
    return out, running


def month_history(store: Store, month: str) -> dict[str, list[Entry]]:
    """Every history generation plus WORK.HIST, kept for one month YYYYMM: account -> entries in statement order."""
    hist = [e for gen in store.history_generations() for e in gen] + store.entries("hist")
    by_account: dict[str, list[Entry]] = {}
    for e in sorted((e for e in hist if e.date[:6] == month), key=lambda e: (e.account, e.date, e.seq, e.leg)):
        by_account.setdefault(e.account, []).append(e)
    return by_account


def bkstm(store: Store, date: str, sets: dict, files: dict) -> Result:
    ctl = store.sysctl()
    reason = rules.operations_refusal("STATEMNT", date, ctl)
    if reason:
        return refused("STATEMNT", date, ctl, reason, ["INITW", "SORT", "STM", "DONE"])
    store.write("sysctl", replace(ctl, statements="S"))
    res, month = Result(), date[:6]
    accounts, customers = store.accounts(), store.customers()
    by_account = month_history(store, month)
    res.lines, statements, ok = [r.line("BKSTM STATEMENTS  PERIOD ", month)], 0, True
    for a in accounts.values():
        entries = by_account.get(a.no, [])
        if entries or a.balance != 0:
            statements += 1
            lines, closing = statement(a, customers.get(a.cust), entries)
            res.lines += lines
            if closing != a.balance:
                ok = False
                res.lines.append(r.line("*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", r.signed(a.balance, 17)))
            res.lines.append("")
            a.stmt_open = closing
    store.save_accounts(accounts)
    res.lines += [r.labelled_count("STATEMENTS", statements),
                  r.line(r.text("BR-S02 CLOSING = MASTER", 30), "PASS" if ok else "FAIL")]
    if ok:
        store.write("sysctl", replace(ctl, statements="Y"))
    else:
        res.rc, res.not_executed = 8, ["DONE"]
    return res


def bkexc(store: Store, date: str, sets: dict, files: dict) -> Result:
    rejects = sorted(store.transactions("valrej") + store.transactions("postrej"),
                     key=lambda t: (ebcdic(t.reason), ebcdic(t.id), t.seq))
    lines = [r.line("BKEXC EXCEPTIONS  BUSINESS DATE ", r.text(date, 8))]
    for reason, group in groupby(rejects, key=lambda t: t.reason):
        group = list(group)
        reason_text = r.text(rules.REASON_TEXT.get(reason, "UNKNOWN REASON"), 25)
        lines += [r.line(reason, " ", reason_text, " ", f"{t.seq:06d}", " ", t.card) for t in group]
        lines.append(r.line("TOTAL ", reason, " ", reason_text, r.count(len(group))))
    lines.append(r.line(r.text("TOTAL EXCEPTIONS", 35), r.count(len(rejects))))
    res = Result(lines=lines)
    record_check(store, res, "EXCEPTOK", date, exceptions="Y")
    return res


def bkcomit(store: Store, date: str, sets: dict, files: dict) -> Result:
    ctl = store.sysctl()
    reason = rules.operations_refusal("COMMIT", date, ctl)
    if reason:
        return refused("COMMIT", date, ctl, reason, ["COMMIT"])
    hist = store.entries("hist")
    if len(hist) > history_capacity(sets.get("COMTSPC", "(TRK,(30,30))")):
        return Result(abends=["COMMIT:SD37"])
    store.add_generation("hist", hist)
    store.write("sysctl", SysCtl(last=date))
    return Result(log=[f"BKCOMIT {date} HISTORY RECORDS {len(hist):07d}"])


def bkrest(store: Store, date: str, sets: dict, files: dict) -> Result:
    ctl = store.sysctl()
    reason = rules.operations_refusal("RESTART", date, ctl)
    if reason:
        return refused("RESTART", date, ctl, reason, ["RESTORE", "REOPEN"])
    record_stage(store, ctl, "RESTORE")
    accounts, customers = store.accounts(), store.customers()
    accounts |= {a.no: a for a in store.newest_backup("acctbk", Account)}
    customers |= {c.id: c for c in store.newest_backup("custbk", Customer)}
    store.save_accounts(accounts)
    store.save_customers(customers)
    record_stage(store, ctl, "OPENED")
    return Result()


def bkfixv(store: Store, date: str, sets: dict, files: dict) -> Result:
    """Test only: WORK.VALID becomes the one given transaction."""
    store.write("valid", [Transaction(c, 1) for c in cards(files["TRANSACTIONS"])])
    return Result()


# ---------- listings ----------

def dump_lines(store: Store) -> list[str]:
    out = []
    for a in store.accounts().values():
        out.append(r.line(a.no, " ", a.cust, " ", a.type, a.status, " ", r.plus(a.balance, 11, 2), " ",
                          r.zero_filled(a.od_limit, 7, 2), " ", r.rate(a.cr_rate), " ", r.rate(a.od_rate), " ",
                          r.text(a.last_act, 8), " ", a.fee_date))
        out.append(r.line(a.no, " ACR ", r.plus(a.acc_cr, 9, 6), " ", r.plus(a.acc_dr, 9, 6), " ",
                          r.plus(a.stmt_open, 11, 2)))
    for c in store.customers().values():
        out.append(r.line(c.id, " ", c.status, " ", c.name))
        out += [r.line(c.id, "   ", x) for x in c.address]
    return out


def bkdump(store: Store, date: str, sets: dict, files: dict) -> Result:
    return Result(lines=dump_lines(store))


def bkhlist(store: Store, date: str, sets: dict, files: dict) -> Result:
    which = sets["HIST"]
    if which == "WORK.HIST":
        entries = store.entries("hist")
    else:
        gens = store.history_generations()
        m = re.fullmatch(r"HIST\((0|-\d+)\)", which)
        chosen = [gens[int(m[1]) - 1]] if m else list(reversed(gens))
        entries = [e for gen in chosen for e in gen]
    return Result(lines=[r.line(e.date, " ", f"{e.seq:06d}", " ", e.leg, " ", e.account, " ", e.type, " ",
                                r.plus(e.amount, 9, 2), " ", r.plus(e.balance, 11, 2), " ", r.text(e.tran_id, 12),
                                " ", e.text) for e in entries])


JOBS = {"BKINIT": bkinit, "BKLOADM": bkloadm, "BKVAL": bkval, "BKBKUP": bkbkup, "BKPOST": bkpost, "BKINT": bkint,
        "BKREC": bkrec, "BKSTM": bkstm, "BKEXC": bkexc, "BKCOMIT": bkcomit, "BKREST": bkrest, "BKDUMP": bkdump,
        "BKHLIST": bkhlist, "BKFIXV": bkfixv}
