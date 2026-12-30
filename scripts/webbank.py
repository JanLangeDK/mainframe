"""The .NET online bank through its browser pages, for the workflow cases: scripts/equivalence.py --impl web.
Users work on the pages and the operator gives the real commands (Bank.Operator), both on the same data. The test program plays only the planned stops and the balances."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import dotnetbank
import webclient

PORT = 15090  # apart from webtest.py, so that both may run at once; qarun.py opens exactly this one


def money(text: str | None) -> str | None:
    return text.replace(",", "") if text is not None else None


def day(text: str | None) -> str | None:
    return None if text in (None, "none yet") else text.replace("-", "")


# The words a person reads on the pages and what they mean in the cases (outcomes: webclient.SENTENCES).
MOVEMENTS = {"Deposit": "DEP", "Withdrawal": "WDL", "Transfer out": "XFO", "Transfer in": "XFI", "Transfer": "XFR", "Overdraft fee": "FEE", "Interest": "INT", "Overdraft interest": "ODI"}
STAGES = {"Opened, nothing posted": "opened", "Posting not finished": "posting_stopped", "Posted, interest to come": "posted", "Interest not finished": "interest_stopped",
          "Interest done, checks and closing to come": "ready_to_close", "Going back to the start of the day": "restore_stopped"}
REASONS = {"P01": "account not found", "P02": "account not active", "P03": "insufficient funds"}


def reason(text: str | None) -> str | None:
    """'P03 insufficient funds' as P03; a code with the words of another one is an error."""
    if text is None:
        return None
    code, words = text.split(" ", 1)
    if code in REASONS and REASONS[code] != words:
        raise ValueError(f"wrong words for a reason: {text}")
    return code


def state(text: str | None) -> str | None:
    return text and text.lower().replace(" ", "_")


class WebBank(dotnetbank.DotnetBank):
    host = None

    def reset(self) -> None:
        super().reset()
        super().perform({"as": "operator", "do": "balances"})  # answers when the data exists
        self.refs = {"UNKNOWN": "ON9999999999"}
        self.host = webclient.Host(self.data, PORT).__enter__()
        self.browsers = {user: webclient.Browser(PORT) for user in ("teller", "supervisor")}
        for user, browser in self.browsers.items():  # once: remembered rights must be found out
            browser.sign_in(user)

    def close(self) -> None:
        if self.host:
            self.host.__exit__()
            self.host = None
        super().close()

    def perform(self, step: dict) -> dict:
        given = {k: v for k, v in step.items() if k not in ("as", "do")}
        if step["as"] == "both":
            return getattr(self, step["do"])(**given)
        if step["as"] in self.browsers and hasattr(self, step["do"]):
            return getattr(self, step["do"])(self.browsers[step["as"]], **given)
        if step["do"] in ("day", "restart", "publish", "archive", "access") and "stop" not in step:
            return self.command(step)
        return super().perform(step)

    def command(self, step: dict) -> dict:
        given = [step["date"]] if "date" in step else [self.access_file(step["list"])] if "list" in step else []
        done = subprocess.run([*dotnetbank.program("Operator", "Bank.Operator"), step["do"], *given, "--data", str(self.data)], capture_output=True, text=True)
        if done.returncode not in (0, 2):
            raise RuntimeError(done.stderr)
        outcome, *reason = done.stdout.splitlines()[0].split()
        return {"outcome": outcome} | ({"reason": reason[0]} if reason and outcome == "refused" else {})

    def access_file(self, name: str) -> str:
        users = json.loads((dotnetbank.ONLINE / "seed/access.json").read_text())
        path = self.data / "list.json"
        path.write_text(json.dumps([u for u in users if name == "usual" or u["Role"] == "Supervisor"]))
        return str(path)

    def name(self, number: str) -> str:
        return next((ref for ref, n in self.refs.items() if n == number), "unknown number") if number else ""

    # --- pages ---

    def find_customer(self, browser, text: str) -> dict:
        page = browser.get("/", q=text)
        one = [page.field(f) for f in ("customer", "name", "customer-status")]
        return {"outcome": page.outcome, "customer": one if one[0] else None, "address": page.field("address"),
                "accounts": [[row[i] for i in (0, 2, 3)] for row in page.table_rows("accounts")]}

    def inquiry(self, browser, account: str) -> dict:
        page = browser.get(f"/accounts/{account}")
        waiting = lambda side: [money(page.field(f"pending-{side}")), int(page.field(f"count-{side}") or 0)]
        return {"outcome": page.outcome, "customer": page.field("customer"), "type": page.field("type"), "status": page.field("status"), "balance": money(page.field("balance")),
                "limit": money(page.field("limit")), "last_active": day(page.field("last-active")), "as_of": day(page.field("as-of")), "pending_out": waiting("out"), "pending_in": waiting("in"),
                "latest": [[self.name(number), money(amount), state(status)] for number, _, amount, status in page.table_rows("latest")]}

    def find(self, browser, ref: str) -> dict:
        return self.request(self.opened(browser, ref))

    def opened(self, browser, ref: str):
        return browser.get("/requests", number=self.refs[ref])

    def new(self, browser, ref: str, type: str):
        """A click on the button for a new request; its page has the number."""
        page = browser.post("/requests", browser.get("/requests"), type=type.capitalize())
        if page.outcome == "not_recorded":
            self.refs[ref] = page.field("number")
        return page

    def issue(self, browser, ref: str, type: str) -> dict:
        page = self.new(browser, ref, type)
        return {"outcome": "issued" if page.outcome == "not_recorded" else page.outcome}

    @staticmethod
    def checked(browser, page, account: str, amount: str, to: str = "", text: str = "CASE"):
        """Fills in the form and looks at the page that asks for confirmation, or at the refusal."""
        return browser.post(f"/requests/{page.field('number')}/check", page, Account=account, To=to, Amount=amount, Text=text)

    @staticmethod
    def confirmed(browser, page):
        return browser.post(f"/requests/{page.field('number')}", page, **{name: page.inputs[name] for name in ("Account", "To", "Amount", "Text")})

    def send(self, browser, page, **typed) -> dict:
        page = self.checked(browser, page, **typed)
        return self.request(self.confirmed(browser, page) if page.outcome == "checked" else page)

    def submit(self, browser, ref: str, type: str, interrupt: str = "", **typed) -> dict:
        page = self.new(browser, ref, type)
        if page.outcome != "not_recorded":
            return {"outcome": page.outcome}
        if interrupt == "before_recording":  # looks at the confirmation and leaves
            self.checked(browser, page, **typed)
            return {"outcome": "no_answer"}
        answer = self.send(browser, page, **typed)
        return {"outcome": "no_answer"} if interrupt else answer  # after_recording: the answer is thrown away

    def finish(self, browser, ref: str, type: str, **typed) -> dict:
        page = self.opened(browser, ref)
        return self.send(browser, page, **typed) if page.outcome == "not_recorded" else self.request(page)

    def same_number(self, ref: str, type: str, first: dict, second: dict, together: bool = False) -> dict:
        teller, supervisor = self.browsers.values()
        pages = [(b, self.checked(b, page, **typed)) for b, page, typed in ((teller, self.new(teller, ref, type), first), (supervisor, self.opened(supervisor, ref), second))]
        with ThreadPoolExecutor(2 if together else 1) as pool:
            outcomes = list(pool.map(lambda one: self.confirmed(*one).outcome, pages))
        return {"outcomes": sorted(outcomes) if together else outcomes}

    def together(self, type: str, by_teller: list[dict], by_supervisor: list[dict]) -> dict:
        def work(user: str, requests: list[dict]) -> list[tuple[str, str]]:
            return [(self.submit(self.browsers[user], f"{user}-{n}", type, **typed)["outcome"], self.refs[f"{user}-{n}"]) for n, typed in enumerate(requests)]
        with ThreadPoolExecutor(2) as pool:
            sent = sum(pool.map(work, self.browsers, (by_teller, by_supervisor)), [])
        return {"recorded": sum(outcome == "recorded" for outcome, _ in sent), "different_numbers": len({number for _, number in sent})}

    def reconciliation(self, browser, day: str) -> dict:
        page = browser.get("/reports/reconciliation", day=self.dashed(day))
        checks = [row[1] for row in page.table_rows("checks")]
        return {"outcome": page.outcome, **{f: money(page.field(f)) for f in ("before", "credits", "debits", "after", "discarded")},
                "checks": checks[:3] or None, "details": checks[3:] == ["PASS"]}

    @staticmethod
    def dashed(day: str) -> str:
        return f"{day[:4]}-{day[4:6]}-{day[6:]}"

    def request(self, page) -> dict:
        return {"outcome": page.outcome, "type": (page.field("type") or "").lower() or None, "amount": money(page.field("amount")), "text": page.field("text"), "account": page.field("account"), "to": page.field("to") or ("" if page.field("account") else None),
                "status": state(page.field("status")), "day": day(page.field("day")), "reason": reason(page.field("reason")), "by": page.field("by"), "owner": page.field("owner")}

    def history(self, browser, account: str, day: str = "") -> dict:
        page = browser.get(f"/accounts/{account}/history", **({"from": self.dashed(day)} if day else {}))
        rows = self.all_rows(browser, page, "movements")
        return {"outcome": page.outcome, "movements": [self.movement(row) for row in rows] if rows else None, "texts": [row[3] for row in rows]}

    @staticmethod
    def all_rows(browser, page, table: str) -> list[list[str]]:
        rows = page.table_rows(table)
        while "next" in page.links:
            page = browser.get(page.links["next"])
            rows += page.table_rows(table)
        return rows

    def statement(self, browser, account: str, month: str = "") -> dict:
        page = browser.get(f"/accounts/{account}/statement", **({"month": f"{month[:4]}-{month[4:]}"} if month else {}))
        rows = page.table_rows("movements")
        return {"outcome": page.outcome, "month": day(page.field("month")), "account": page.field("account"), "customer": page.field("customer"), "address": [row[0] for row in page.table_rows("address")] or None,
                "opening": money(page.field("opening")), "movements": [self.movement(row) for row in rows] if page.field("opening") else None, "closing": money(page.field("closing"))}

    def exceptions(self, browser, day: str) -> dict:
        page = browser.get("/reports/exceptions", day=self.dashed(day))
        rows = self.all_rows(browser, page, "rejected")
        total = page.field("total")
        return {"outcome": page.outcome, "total": total and int(total), "rejected": [[reason(why), self.name(number), MOVEMENTS[kind], account, money(amount)]
                                                                                    for why, number, kind, account, amount in rows] if total else None}

    def status(self, browser) -> dict:
        page = browser.get("/reports")
        mark = lambda name: {"yes": True, "no": False}.get(page.field(name))
        started = page.field("in-progress")
        return {"outcome": page.outcome, "last_completed": day(page.field("last-completed")), "shown_day": day(page.field("shown-day")), "open": page.outcome == "shown",
                "in_progress": None if started == "none" else day(started), "stage": STAGES[page.field("stage")] if page.field("stage") else None, **{name: mark(name) for name in ("reconciled", "exceptions", "statements")}}

    def movement(self, row: list[str]) -> list[str]:
        date, kind, number, _, amount, balance = row
        why = balance.removeprefix("Rejected: ")
        return [day(date), MOVEMENTS[kind], self.name(number), money(amount), f"rejected {reason(why)}" if why != balance else money(balance)]
