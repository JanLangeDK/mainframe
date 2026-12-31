"""A browser without a screen for the .NET online bank: starts the web program, signs in, opens pages, sends forms, reads what a page shows."""
import http.client
import http.cookiejar
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import dotnetbank

VOID = {"input", "meta", "link", "br"}
TAKEN = "address already in use"
# What a page must say in words for each outcome; other outcomes show their data and no message.
SENTENCES = {
    "checked": "Ready to record. Funds are decided on the business day.",
    "recorded": "Recorded. The balance changes when the business day is posted.",
    "already_recorded": "This request is already recorded. Nothing was recorded a second time.",
    "number_used_for_another_request": "Not recorded: this number already holds the request below.",
    "account_invalid": "The account number has ten digits.", "to_account_invalid": "The number of the account to pay into has ten digits.", "same_account": "The two accounts must differ.",
    "account_not_active": "This account is not active.", "to_account_not_found": "The account to pay into does not exist.", "to_account_not_active": "The account to pay into is not active.",
    "amount_invalid": "Type the amount with digits and at most two decimals, such as 100.50.", "amount_not_positive": "The amount must be more than zero.", "amount_too_large": "The largest amount is 50,000.00.",
    "text_invalid": "The text has at most 24 letters, digits or signs.", "supervisor_only": "Only a supervisor may see this.", "no_access": "You are not on the access list of this bank.",
    "no_customer": "No customer found. Type the beginning of the name, or a customer number of eight digits.", "account_not_authorized": "This account does not exist or is not one of yours.",
    "account_not_found": "This account does not exist.", "never_issued": "This number was never given out.", "belongs_to_another_user": "This request belongs to another user.",
    "expired": "This number was never used and has expired."}
NOTHING = {"Nothing to show.", "No statement. Statements are made by the business day that ends a month."}  # outcome none


class Host:
    """The running web program; leaving the block stops it as Ctrl+C does."""

    def __init__(self, data: Path, port: int, **env: str):
        self.port, self.env = port, os.environ | env
        self.command = [*dotnetbank.program("Web", "Bank.Web"), "--port", str(port), "--data", str(data)]

    def __enter__(self) -> "Host":
        deadline = time.monotonic() + 120
        while not self.started():  # another test (QA, an evaluation) may use this port now: that one error is worth waiting for
            if TAKEN not in self.said() or time.monotonic() > deadline:
                raise RuntimeError(f"the application did not start:\n{self.said()[:3000]}")
            time.sleep(0.5)
        return self

    def said(self) -> str:
        self.log.seek(0)
        return self.log.read()

    def started(self) -> bool:
        self.log = tempfile.TemporaryFile("w+")
        self.process = subprocess.Popen(self.command, env=self.env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(200):
            if self.process.poll() is not None:
                break
            try:
                self.get("/health")
            except (ConnectionError, http.client.HTTPException):
                time.sleep(0.05)
                continue
            if self.listening():
                return True
            time.sleep(0.05)
        self.__exit__()
        return False

    def __exit__(self, *_) -> None:
        self.process.terminate()
        self.exit = self.process.wait(20)

    def get(self, path: str, host: str = "") -> tuple[int, str]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        connection.request("GET", path, headers={"Host": host or f"localhost:{self.port}"})
        answer = connection.getresponse()
        return answer.status, answer.read().decode()

    def listening(self) -> bool:
        return f"127.0.0.1:{self.port}" in self.sockets()

    def sockets(self) -> set[str]:
        """Every address the process has open."""
        listed = subprocess.run(["lsof", "-nP", "-a", "-p", str(self.process.pid), "-i", "-Fn"], capture_output=True, text=True).stdout
        return {line[1:] for line in listed.splitlines() if line.startswith("n")}


class Page(HTMLParser):
    """What a page shows: the outcome, the text of every element with data-f, the rows of tables with data-f, the fields of its form."""

    def __init__(self, status: int, url: str, text: str):
        super().__init__()
        self.status, self.url, self.html = status, url, text
        self.told, self.message, self.fields, self.rows, self.inputs, self.links = "", "", {}, {}, {}, {}
        self.open: list[tuple[str, dict]] = []
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        given = dict(attrs)
        self.told = given.get("data-outcome", self.told)
        if tag == "input" and "name" in given:
            self.inputs[given["name"]] = given.get("value") or ""
        if tag == "a" and "rel" in given:
            self.links[given["rel"]] = given["href"]
        if "data-f" in given:
            self.rows.setdefault(given["data-f"], []) if tag == "tbody" else self.fields.setdefault(given["data-f"], "")
        table = self.table()
        if table and tag == "tr":
            self.rows[table].append([])
        if table and tag == "td":
            self.rows[table][-1].append("")
        if tag not in VOID:
            self.open.append((tag, given))

    def handle_endtag(self, tag: str) -> None:
        while self.open and self.open.pop()[0] != tag:
            pass

    def handle_data(self, data: str) -> None:
        self.message += data if any("role" in given for _, given in self.open) else ""
        for tag, given in self.open:
            if "data-f" in given and tag != "tbody":
                self.fields[given["data-f"]] += data
        table = self.table()
        if table and any(tag == "td" for tag, _ in self.open):
            self.rows[table][-1][-1] += data

    @property
    def outcome(self) -> str:
        """The outcome, when the sentence a person reads says the same."""
        message = " ".join(self.message.split())
        right = message in NOTHING if self.told == "none" else message == SENTENCES.get(self.told, message if self.told in ("wrong_input", "unknown_user") else "")
        if not right:
            raise ValueError(f"the page says {message!r} for {self.told}")
        return self.told

    def table(self) -> str:
        return next((given["data-f"] for tag, given in self.open if tag == "tbody" and "data-f" in given), "")

    def field(self, name: str) -> str | None:
        return " ".join(self.fields[name].split()) if name in self.fields else None

    def table_rows(self, name: str) -> list[list[str]]:
        return [[" ".join(cell.split()) for cell in row] for row in self.rows.get(name, [])]


class Browser:
    """One person's browser with its own cookies."""

    def __init__(self, port: int):
        self.base = f"http://localhost:{port}"
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(self, path: str, **query: str) -> Page:
        return self.fetch(path + ("?" + urllib.parse.urlencode(query) if query else ""))

    def post(self, path: str, page: Page, **fields: str) -> Page:
        """Sends the form of `page`: its hidden fields and what is typed."""
        hidden = {name: value for name, value in page.inputs.items() if name.startswith("__")}
        return self.fetch(path, urllib.parse.urlencode(hidden | fields).encode())

    def fetch(self, path: str, body: bytes | None = None) -> Page:
        try:
            answer = self.opener.open(self.base + path, body, timeout=60)
        except urllib.error.HTTPError as e:
            answer = e
        return Page(answer.status, re.sub(r"^https?://[^/]+", "", answer.url), answer.read().decode())

    def sign_in(self, user: str) -> Page:
        return self.post("/sign-in", self.get("/sign-in"), user=user)
