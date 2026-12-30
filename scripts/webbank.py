"""The .NET online bank through its browser pages, for the workflow cases: scripts/equivalence.py --impl web.
Users work on the pages; what has no page yet, and the operator's commands and stops, are played by the test program on the same data."""
import dotnetbank
import webclient

PORT = 15090  # apart from webtest.py, so that both may run at once; qarun.py opens exactly this one


def money(text: str | None) -> str | None:
    return text.replace(",", "") if text is not None else None


def day(text: str | None) -> str | None:
    return None if text in (None, "none yet") else text.replace("-", "")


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
        on_page = getattr(self, step["do"], None) if step["as"] in self.browsers else None
        if on_page:
            return on_page(self.browsers[step["as"]], **{k: v for k, v in step.items() if k not in ("as", "do")})
        answer = super().perform(step)
        if "ref" in step and answer.get("number"):
            self.refs[step["ref"]] = answer["number"]
        return answer

    def name(self, number: str) -> str:
        return next((ref for ref, n in self.refs.items() if n == number), "unknown number") if number else ""

    # --- pages ---

    def find_customer(self, browser, text: str) -> dict:
        page = browser.get("/", q=text)
        one = [page.field(f) for f in ("customer", "name", "customer-status")]
        return {"outcome": page.outcome, "customer": one if one[0] else None, "address": page.field("address"),
                "accounts": [[row[i]["text"] for i in (0, 2, 3)] for row in page.table_rows("accounts")]}

    def inquiry(self, browser, account: str) -> dict:
        page = browser.get(f"/accounts/{account}")
        waiting = lambda side: [money(page.field(f"pending-{side}")), int(page.field(f"count-{side}") or 0)]
        return {"outcome": page.outcome, "customer": page.field("customer"), "type": page.field("type"), "status": page.field("status"), "balance": money(page.field("balance")),
                "limit": money(page.field("limit")), "as_of": day(page.field("as-of")), "pending_out": waiting("out"), "pending_in": waiting("in"),
                "latest": [[self.name(number["text"]), money(amount["text"]), status["text"].lower().replace(" ", "_")] for number, _, amount, status in page.table_rows("latest")]}

    def find(self, browser, ref: str) -> dict:
        return self.request(browser.get("/requests", number=self.refs[ref]))

    def request(self, page) -> dict:
        return {"outcome": page.outcome, "type": (page.field("type") or "").lower() or None, "amount": money(page.field("amount")), "text": page.field("text"), "account": page.field("account"), "to": page.field("to"),
                "status": page.codes.get("status"), "day": day(page.field("day")), "reason": page.codes.get("reason"), "by": page.field("by"), "owner": page.field("owner")}

    def history(self, browser, account: str, day: str = "") -> dict:
        page = browser.get(f"/accounts/{account}/history", **({"from": f"{day[:4]}-{day[4:6]}-{day[6:]}"} if day else {}))
        rows, outcome = page.table_rows("movements"), page.outcome
        while "next" in page.links:
            page = browser.get(page.links["next"])
            rows += page.table_rows("movements")
        return {"outcome": outcome, "movements": [self.movement(row) for row in rows] if rows else None, "texts": [row[3]["text"] for row in rows]}

    def movement(self, row: list[dict]) -> list[str]:
        date, kind, number, _, amount, balance = row
        return [day(date["text"]), kind["code"], self.name(number["text"]), money(amount["text"]), f"rejected {balance['reason']}" if balance["reason"] else money(balance["text"])]
