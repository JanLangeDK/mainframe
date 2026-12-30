"""Tests of the .NET online bank as a running web application: starts it on this computer with temporary data. No MVS.

Usage: uv run scripts/webtest.py [host] [pages] [requests] [stops] [demo]     (default: every part)
host: start, health, only this computer, clean stop, data kept over a restart, damaged data never replaced.
pages: sign-in on every page, forged forms, foreign accounts and numbers, text from users, wrong input, long lists.
requests: double clicks, sending without the check, reports for the supervisor only, pages read while a business day runs.
stops: the web program and the operator's command killed at any moment (kill -9), then going on.
demo: the demonstration of modernization/online/DEMO.md with the figures of the mainframe's (tests/online/demo.json); a copy of the data made while the program runs, put back.
Exit: 0 all pass | 2 any failure
"""
import argparse
import http.client
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import dotnetbank
import webbank
import webclient
from mflib import config, jobs

PORT = 15080  # not the port people use (5080); qarun.py opens exactly this one
OPEN_TO_ALL = {"ASPNETCORE_URLS": "http://0.0.0.0:15081", "Kestrel__Endpoints__Open__Url": "http://0.0.0.0:15082", "PORT": "15083", "DATA": "/nowhere"}


def host_checks(folder: Path) -> dict[str, bool]:
    document = folder / "bank.json"
    with webclient.Host(folder, PORT, **OPEN_TO_ALL) as first:
        checks = {"health answers without MVS": first.get("/health") == (200, '{"status":"ok"}'),
                  "listens on this computer only, whatever the environment says": first.sockets() == {f"127.0.0.1:{PORT}", f"[::1]:{PORT}"},
                  "no package is needed, only .NET itself": packages() == set(),
                  "a request in the name of another site is refused": first.get("/health", host="bank.example")[0] == 400}
    created = document.read_bytes()
    checks |= {"stops cleanly": first.exit == 0, "the first start creates the synthetic data": len(json.loads(created)["Loaded"]) > 0}
    with webclient.Host(folder, PORT) as second:
        second.get("/health")
    checks["a restart keeps the data"] = second.exit == 0 and document.read_bytes() == created
    with webclient.Host(folder, PORT) as third:
        document.write_text("damaged")
        checks["health notices damaged data"] = third.get("/health")[0] == 503
    checks |= {f"data that is {text!r} stops the start and is not replaced": refused(folder, document, text) for text in ("damaged", "null", "{}")}
    return checks


def packages() -> set[str]:
    """Every library the compiler took that is not a project of this repository."""
    found = [json.loads(p.read_text())["libraries"] for p in dotnetbank.ARTIFACTS.glob("obj/*/project.assets.json")]
    return {name for libraries in found for name, library in libraries.items() if library["type"] != "project"}


def refused(folder: Path, document: Path, text: str) -> bool:
    document.write_text(text)
    try:
        with webclient.Host(folder, PORT):
            return False
    except RuntimeError:
        return document.read_text() == text


def page_checks(folder: Path) -> dict[str, bool]:
    """What the workflow cases (equivalence.py --impl web) do not ask: the way to the pages, not the answers on them."""
    bank = dotnetbank.DotnetBank()
    bank.reset(folder)
    own = [bank.perform({"as": "teller", "do": "submit", "ref": f"R{n}", "type": "deposit", "account": "0000001001", "amount": f"{n}.00", "text": "<b>&\"RENT'  X"}) for n in range(1, 24)]
    foreign = bank.perform({"as": "supervisor", "do": "submit", "ref": "S1", "type": "deposit", "account": "0000002001", "amount": "77.77"})
    bank.perform({"as": "operator", "do": "day", "date": "20261202"})
    paths = ["/", "/?q=ANNA", "/accounts/0000001001", "/accounts/0000001001/history", "/accounts/0000001001/statement", "/requests", "/reports", "/reports/exceptions", "/reports/reconciliation", f"/requests/{own[0]['number']}"]
    with webclient.Host(folder, PORT) as host:
        nobody, teller = webclient.Browser(PORT), webclient.Browser(PORT)
        form = nobody.get("/sign-in")
        checks = {"every page asks for a sign-in first": all(nobody.get(p).url.startswith("/sign-in") for p in paths),
                  "an unknown user is refused": nobody.post("/sign-in", form, user="root").status == 400 and nobody.get("/").url.startswith("/sign-in"),
                  "a form that is not from this site is refused": nobody.fetch("/sign-in", b"user=supervisor").status == 400 and nobody.get("/").url.startswith("/sign-in")}
        teller.sign_in("teller")
        checks["every page opens after it"] = all(teller.get(p).status == 200 for p in paths)
        refused = [teller.get("/accounts/0000003001"), teller.get("/accounts/0000009999"), teller.get("/accounts/0000003001/history"), teller.get(f"/requests/{foreign['number']}")]
        checks["another one's account and number show nothing"] = not any("77.77" in p.html or "CARA" in p.html or "1,000.00" in p.html for p in refused)
        checks["not yours and does not exist look the same"] = content(refused[0]).replace("0000003001", "") == content(refused[1]).replace("0000009999", "")
        page = teller.get(f"/requests/{own[0]['number']}")
        checks["text of a user is shown as text, spaces included"] = page.fields["text"] == "<b>&\"RENT'  X" and "<b>" not in page.html and '<dd class="kept" data-f="text">' in page.html
        first = teller.get("/accounts/0000001001/history")
        second = teller.get(first.links["next"])
        checks["a long history comes in pages"] = [len(p.table_rows("movements")) for p in (first, second)] == [20, 3] and "next" not in second.links
        checks["wrong input is an error of the user"] = [teller.get(p).status for p in ("/accounts/1/history?from=yesterday", "/requests?status=lost", "/nothing", "/accounts/0000001001/history?page=-5", "/accounts/0000001001/statement?month=x", "/accounts/0000001001/statement?month=2026-13")] == [400, 400, 404, 200, 400, 400]
        checks["an empty choice is none"] = [teller.get(p).outcome for p in ("/accounts/0000001001/history?from=", "/accounts/0000001001/statement?month=", "/requests?number=")] == ["shown", "none", "search"]
        answer = urllib.request.urlopen(f"http://localhost:{PORT}/sign-in")
        checks["pages run no script and are not kept"] = "default-src 'none'" in answer.headers["Content-Security-Policy"] and "script-src" not in answer.headers["Content-Security-Policy"] and "no-store" in answer.headers["Cache-Control"]
        checks["a forged form signs nobody out"] = teller.fetch("/sign-out", b"x=1").status == 400 and teller.get("/").status == 200 and not teller.get("/").url.startswith("/sign-in")
        teller.post("/sign-out", teller.get("/"))
        checks["after signing out the pages are closed"] = teller.get("/").url.startswith("/sign-in")
    bank.close()
    return checks | {"stops cleanly": host.exit == 0}


DRAFT = {"Account": "0000001001", "To": "", "Amount": "1.00", "Text": "CLICK"}
DAY = "20261202"


def operator(folder: Path, *words: str) -> subprocess.Popen:
    return subprocess.Popen([*dotnetbank.program("Operator", "Bank.Operator"), *words, "--data", str(folder)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def signed_in(user: str) -> webclient.Browser:
    browser = webclient.Browser(PORT)
    browser.sign_in(user)
    return browser


def new_deposit(browser: webclient.Browser) -> webclient.Page:
    return browser.post("/requests", browser.get("/requests"), type="Deposit")


def request_checks(folder: Path) -> dict[str, bool]:
    with webclient.Host(folder, PORT) as host, ThreadPoolExecutor(8) as pool:
        teller, supervisor = signed_in("teller"), signed_in("supervisor")
        checks = {"a type that does not exist gets no number": teller.post("/requests", teller.get("/requests"), type="7").status == 400}
        form = new_deposit(teller)
        checks["the first number is the first one"] = form.field("number") == "ON0000000001"
        url = form.url
        clicks = sorted(page.outcome for page in pool.map(lambda _: teller.post(url, form, **DRAFT), range(8)))
        checks["eight clicks at once record one request"] = clicks == ["already_recorded"] * 7 + ["recorded"] and len(teller.get("/requests").table_rows("requests")) == 1
        form = new_deposit(teller)
        refused = [teller.post(form.url, form, **DRAFT | wrong).outcome for wrong in ({"Account": "0000003001"}, {"Amount": "-1"}, {"Amount": "1e3"}, {"Text": "x" * 25}, {"Account": ""})]
        checks["sending without the check is judged the same"] = refused == ["account_not_authorized", "amount_invalid", "amount_invalid", "text_invalid", "account_invalid"]
        checks["a refusal keeps what was typed"] = teller.post(f"{form.url}/check", form, **DRAFT | {"Amount": "abc"}).inputs["Amount"] == "abc"
        checks["a forged form records nothing"] = teller.fetch(form.url, urllib.parse.urlencode(DRAFT).encode()).status == 400 and teller.get(form.url).outcome == "not_recorded"
        checks["a form that is too large is refused"] = teller.post(form.url, form, **DRAFT | {"Text": "x" * 100_000}).status in (400, 413)
        form = teller.post("/requests", teller.get("/requests"), type="Transfer")
        shown = teller.post(f"{form.url}/check", form, Account="0000001001", To="0000001002", Amount="1234.5", Text="LOOK")
        checks["the confirmation shows what will be recorded, and that it is not yet"] = [shown.field(f) for f in ("status", "type", "amount", "account", "to", "text", "owner")] == [
            "Not recorded", "Transfer", "1,234.50", "0000001001", "0000001002", "LOOK", "teller"]
        checks["reports are for the supervisor"] = [teller.get(p).outcome for p in ("/reports", "/reports/exceptions", "/reports/reconciliation")] == ["supervisor_only"] * 3
        checks |= list_checks(teller, supervisor)
        day, seen = operator(folder, "day", DAY), set()
        while day.poll() is None:
            page = supervisor.get("/accounts/0000001001")
            seen.add((page.status, page.field("balance"), page.field("as-of"), page.field("pending-in"), page.table_rows("latest")[0][3]))
        checks["while a day runs a page shows the old or the new state, never a mixture"] = day.returncode == 0 and seen <= {
            (200, "1,500.00", "none yet", "1.00", status) for status in ("Pending", "In batch")} | {(200, "1,501.00", "2026-12-02", "0.00", "Posted")}
        closed = supervisor.get("/reports/reconciliation?day=")
        checks["a report without a day is the last one, for the supervisor"] = closed.field("day") == "2026-12-02" and "2026-12-02" not in teller.get("/reports/reconciliation").html
    return checks | operator_checks(folder) | {"stops cleanly": host.exit == 0}


def operator_checks(folder: Path) -> dict[str, bool]:
    """Wrong use of the operator's command."""
    before, nowhere, wrong = (folder / "bank.json").read_bytes(), folder / "typo", folder / "wrong.json"
    checks = {"the operator's command makes no bank": [operator(nowhere, *words).wait() for words in (("status",), ("day", DAY), ("dya",))] == [2, 2, 5] and not (nowhere / "bank.json").exists()}
    answers = []
    for text in ("{", "null", "[null]", '[{"User": "x", "Role": "Teller"}]', '[{"User": "x", "Role": 1, "Accounts": []}]', '[{"User": "x", "Role": "Teller", "Accounts": [null]}]'):
        wrong.write_text(text)
        done = operator(folder, "access", str(wrong))
        answers.append((done.communicate()[0].splitlines()[0], done.returncode))
    checks["a wrong access list is refused and the old one stays"] = answers == [("refused wrong_list", 2)] * 6 and (folder / "bank.json").read_bytes() == before
    return checks


def list_checks(teller: webclient.Browser, supervisor: webclient.Browser) -> dict[str, bool]:
    form = supervisor.post("/requests", supervisor.get("/requests"), type="Withdrawal")
    supervisor.post(form.url, form, Account="0000002001", To="", Amount="2.00", Text="")
    listed = lambda browser, path: [row[1:] for row in browser.get(path).table_rows("requests")]
    own, other = ["Deposit", "0000001001", "1.00", "Pending"], ["Withdrawal", "0000002001", "2.00", "Pending"]
    return {"the list has a teller's own requests, and all for a supervisor": listed(teller, "/requests") == [own] and listed(supervisor, "/requests") == [other, own],
            "the list can be asked for one status": listed(supervisor, "/requests?status=Pending") == [other, own] and listed(supervisor, "/requests?status=Posted") == []}


def stop_checks(folder: Path) -> dict[str, bool]:
    answered = []

    def work(browser: webclient.Browser) -> None:
        try:
            while True:
                form = new_deposit(browser)
                if browser.post(form.url, form, **DRAFT).outcome == "recorded":
                    answered.append(form.url)
        except (OSError, http.client.HTTPException, KeyError):
            return  # the program is gone

    for _ in range(3):
        with webclient.Host(folder, PORT) as host, ThreadPoolExecutor(2) as pool:
            browsers = [signed_in("teller"), signed_in("supervisor")]
            for browser in browsers:
                pool.submit(work, browser)
            time.sleep(0.7)
            host.process.kill()
    with webclient.Host(folder, PORT):
        supervisor = signed_in("supervisor")
        checks = {"killed while recording: every request that was answered is there, once": len(answered) > 5 and len(set(answered)) == len(answered)
                  and all(supervisor.get(url).field("status") == "Pending" for url in answered)}
        total = int(supervisor.get("/accounts/0000001001").field("count-in"))
        killed, day = 0, operator(folder, "day", DAY)
        for wait in (0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24):
            time.sleep(wait)
            if day.poll() is None:
                day.kill()
                killed += 1
            day.wait()
            state = supervisor.get("/reports")
            started, completed, shown = (state.field(f) for f in ("in-progress", "last-completed", "shown-day"))
            day = operator(folder, "restart" if started != "none" else "publish" if completed != shown else "day", DAY)
        day.wait()
        if supervisor.get("/reports").field("in-progress") != "none":
            operator(folder, "restart", DAY).wait()
        page = supervisor.get("/accounts/0000001001")
        checks["killed during the day and restarted: the result of a day without a stop"] = killed > 0 and page.field("balance") == f"{1500 + total:,}.00" and page.field("count-in") == "0"
        report = supervisor.get("/reports/reconciliation")
        checks["and it reconciles"] = report.field("credits") == f"{total:,}.00" and all(row[1] == "PASS" for row in report.table_rows("checks"))
    return checks


def enter(browser: webclient.Browser, type: str, amount: str, account: str, to: str = "") -> str:
    """One request the way a person enters it: number, form, check, confirm."""
    form = browser.post("/requests", browser.get("/requests"), type=type)
    check = browser.post(f"{form.url}/check", form, Account=account, To=to, Amount=amount, Text="")
    return browser.post(form.url, check, **{name: check.inputs[name] for name in DRAFT}).outcome


def demo_checks(folder: Path) -> dict[str, bool]:
    want = json.loads((config.REPO / "tests/online/demo.json").read_text())
    pending = [line.split()[-1] for line in want["pending_of_1001"]]
    with webclient.Host(folder, PORT):
        teller, supervisor = signed_in("teller"), signed_in("supervisor")
        sent = [enter(teller, *request) for request in (("Deposit", "100", "0000001001"), ("Withdrawal", "25", "0000001001"), ("Withdrawal", "5000", "0000002001"),
                                                              ("Transfer", "100.50", "0000001001", "0000001002"))]
        before = teller.get("/accounts/0000001001")
        shutil.copy(folder / "bank.json", folder / "backup.json")
        checks = {"four requests are recorded": sent == ["recorded"] * 4, "posted and waiting as on the mainframe": [before.field(f) for f in ("balance", "pending-out", "pending-in")] == pending,
                  "the operator's command completes the day": operator(folder, "day", want["day"]).wait() == 0}
        balances = {account: supervisor.get(f"/accounts/{account}").field("balance").replace(",", "") for account in want["balances"]}
        rows = teller.get("/accounts/0000001001/history").table_rows("movements")
        checks |= {"balances as on the mainframe": balances == want["balances"],
                   "history as on the mainframe": [[webbank.MOVEMENTS[row[1]], row[4].lstrip("-")] for row in rows] == want["history_of_1001"],
                   "statement as on the mainframe": teller.get("/accounts/0000001002/statement").field("closing") == want["closing_of_1002"],
                   "the rejected one says why": teller.get("/accounts/0000002001/history").table_rows("movements")[0][5] == "Rejected: P03 insufficient funds",
                   "every check of the day passes": [row[1] for row in supervisor.get("/reports/reconciliation").table_rows("checks")] == ["PASS"] * 4}
    (folder / "backup.json").replace(folder / "bank.json")
    with webclient.Host(folder, PORT):
        again = signed_in("teller").get("/accounts/0000001001")
        checks["the copy made while running, put back, is the bank of that moment"] = [again.field(f) for f in ("balance", "pending-out", "pending-in")] == pending
    return checks


def content(page: webclient.Page) -> str:
    """The page without its frame, which holds a new token every time."""
    return page.html[page.html.index("<main"):page.html.index("</main>")]


PARTS = {"host": host_checks, "pages": page_checks, "requests": request_checks, "stops": stop_checks, "demo": demo_checks}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("parts", nargs="*", choices=[*PARTS, []])
    names = ap.parse_args().parts or list(PARTS)
    dotnetbank.build()
    failed = 0
    for name in names:
        with tempfile.TemporaryDirectory(prefix="bank-") as folder:
            for check, ok in PARTS[name](Path(folder)).items():
                print(f"{'PASS' if ok else 'FAIL'}  {name}: {check}", flush=True)
                failed += not ok
    return jobs.FAILED if failed else jobs.OK


if __name__ == "__main__":
    sys.exit(main())
