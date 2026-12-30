"""Use cases that prepare data: BKINIT (empty datasets), BKLOADM (masters from load cards) and the test-only BKFIXV."""
from decimal import Decimal

from ..domain import collation
from ..domain.model import Account, Customer, DayState, Request
from ..domain.policies import NO_DAY_COMPLETED, digits
from .common import Job, Outcome, record_check
from .listings import dump


def initialise(job: Job) -> Outcome:
    s = job.store
    for group in ("history", "account-backups", "customer-backups"):
        s.create_group(group)
    s.add_generation("history", [])          # day 0
    s.save_day_state(DayState(last_completed=NO_DAY_COMPLETED))
    s.save_requests("valid", [])
    s.save_requests("rejected", [])
    s.delete_controls("BKVAL")
    return Outcome()


def parse_account(card: str) -> Account | None:
    """ACCTLOAD card: None when a money or rate field is not numeric."""
    raw = [card[21:34], card[34:43], card[43:48], card[48:53], card[53:62], card[62:71]]
    if not all(digits(x) for x in raw):
        return None
    balance, limit, cr, odr, acr, adr = (Decimal(x) for x in raw)
    balance = (-balance if card[20] == "-" else balance) / 100
    return Account(card[0:10], card[10:18], card[18], card[19], balance, limit / 100, cr / 100000, odr / 100000,
                   acr / 1000000, adr / 1000000, balance, card[71:79].rstrip())


class Loader:
    def __init__(self):
        self.errors: list[str] = []

    def accounts(self, cards: list[str]) -> dict[str, Account]:
        out, prev = {}, None
        for c in sorted(cards, key=lambda x: collation.key(x[0:10])):
            account = parse_account(c)
            if prev is not None and collation.key(c[0:10]) <= collation.key(prev):
                self.errors.append(f"BKLOAD ACCOUNT OUT OF SEQUENCE {c[0:10]}")
            elif account is None:
                self.errors.append(f"BKLOAD ACCOUNT NOT NUMERIC {c[0:10]}")
            else:
                out[account.no] = account
            prev = c[0:10]
        return out

    def customers(self, cards: list[str]) -> dict[str, Customer]:
        out, current, prev = {}, None, None
        for c in sorted(cards, key=lambda x: (collation.key(x[1:9]), collation.key(x[0]), collation.key(x[9]))):
            cid = c[1:9]
            if c[0] == "1":
                if prev is not None and collation.key(cid) <= collation.key(prev):
                    self.errors.append(f"BKLOAD CUSTOMER OUT OF SEQUENCE {cid}")
                current = out[cid] = Customer(cid, c[9], c[10:40].rstrip())
                prev = cid
            elif c[0] == "2" and cid == prev and c[9] in "123":
                current.address[int(c[9]) - 1] = c[10:40].rstrip()
            else:
                self.errors.append(f"BKLOAD BAD CUSTOMER CARD {c[0:9]}")
        return out


def load_masters(job: Job) -> Outcome:
    out = Outcome()
    record_check(job, out, "RELOAD", reconciled="")     # new masters were never reconciled
    if out.rc:
        out.skipped = ["SRTACC", "SRTCUS", "LOAD", "DEFINE", "DUMP"]
        return out
    loader = Loader()
    accounts = loader.accounts(job.files.get("ACCOUNTS", []))
    customers = loader.customers(job.files.get("CUSTOMERS", []))
    if loader.errors:
        return Outcome(rc=12, skipped=["DEFINE", "DUMP"], log=loader.errors)
    job.store.save_accounts(accounts)
    job.store.save_customers(customers)
    return Outcome(report=dump(job.store))


def replace_valid(job: Job) -> Outcome:
    """Test only: the day's valid requests become the one given card."""
    job.store.save_requests("valid", [Request(c[:80].ljust(80), 1) for c in job.files["TRANSACTIONS"]])
    return Outcome()
