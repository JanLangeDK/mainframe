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


class Host:
    """The running web program; leaving the block stops it as Ctrl+C does."""

    def __init__(self, data: Path, port: int, **env: str):
        self.port, self.env = port, os.environ | env
        self.command = [*dotnetbank.program("Web", "Bank.Web"), "--port", str(port), "--data", str(data)]

    def __enter__(self) -> "Host":
        self.log = tempfile.TemporaryFile("w+")
        self.process = subprocess.Popen(self.command, env=self.env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(200):
            if self.process.poll() is not None:
                break
            try:
                self.get("/health")
                return self
            except ConnectionRefusedError:
                time.sleep(0.05)
        self.__exit__()
        self.log.seek(0)
        raise RuntimeError(f"the application did not start:\n{self.log.read()[-1500:]}")

    def __exit__(self, *_) -> None:
        self.process.terminate()
        self.exit = self.process.wait(20)

    def get(self, path: str, host: str = "") -> tuple[int, str]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        connection.request("GET", path, headers={"Host": host or f"localhost:{self.port}"})
        answer = connection.getresponse()
        return answer.status, answer.read().decode()

    def sockets(self) -> set[str]:
        """Every address the process has open."""
        listed = subprocess.run(["lsof", "-nP", "-a", "-p", str(self.process.pid), "-i", "-Fn"], capture_output=True, text=True).stdout
        return {line[1:] for line in listed.splitlines() if line.startswith("n")}


class Page(HTMLParser):
    """What a page shows: the outcome, the text of every element with data-f, the rows of tables with data-f, the fields of its form."""

    def __init__(self, status: int, url: str, text: str):
        super().__init__()
        self.status, self.url, self.html = status, url, text
        self.outcome, self.fields, self.codes, self.rows, self.inputs, self.links = "", {}, {}, {}, {}, {}
        self.open: list[tuple[str, dict]] = []
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        given = dict(attrs)
        self.outcome = given.get("data-outcome", self.outcome)
        if tag == "input" and "name" in given:
            self.inputs[given["name"]] = given.get("value") or ""
        if tag == "a" and "rel" in given:
            self.links[given["rel"]] = given["href"]
        if "data-f" in given:
            self.rows.setdefault(given["data-f"], []) if tag == "tbody" else self.fields.setdefault(given["data-f"], "")
            self.codes[given["data-f"]] = given.get("data-code")
        table = self.table()
        if table and tag == "tr":
            self.rows[table].append([])
        if table and tag == "td":
            self.rows[table][-1].append({"text": "", "code": given.get("data-code"), "reason": given.get("data-reason")})
        if tag not in VOID:
            self.open.append((tag, given))

    def handle_endtag(self, tag: str) -> None:
        while self.open and self.open.pop()[0] != tag:
            pass

    def handle_data(self, data: str) -> None:
        for tag, given in self.open:
            if "data-f" in given and tag != "tbody":
                self.fields[given["data-f"]] += data
        table = self.table()
        if table and any(tag == "td" for tag, _ in self.open):
            self.rows[table][-1][-1]["text"] += data

    def table(self) -> str:
        return next((given["data-f"] for tag, given in self.open if tag == "tbody" and "data-f" in given), "")

    def field(self, name: str) -> str | None:
        return " ".join(self.fields[name].split()) if name in self.fields else None

    def table_rows(self, name: str) -> list[list[dict]]:
        return [[cell | {"text": " ".join(cell["text"].split())} for cell in row] for row in self.rows.get(name, [])]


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
