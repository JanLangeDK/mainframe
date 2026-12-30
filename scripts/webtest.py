"""Tests of the .NET online bank as a running web application: starts it on this computer with temporary data. No MVS.

Usage: uv run scripts/webtest.py [host] [pages]     (default: every part)
host: start, health, only this computer, clean stop, data kept over a restart, damaged data never replaced.
pages: sign-in on every page, forged forms, foreign accounts and numbers, text from users, wrong input, long lists.
Exit: 0 all pass | 2 any failure
"""
import argparse
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

import dotnetbank
import webclient
from mflib import jobs

PORT = 15080  # not the port people use (5080); qarun.py opens exactly this one
OPEN_TO_ALL = {"ASPNETCORE_URLS": "http://0.0.0.0:15081", "Kestrel__Endpoints__Open__Url": "http://0.0.0.0:15082", "PORT": "15083", "DATA": "/nowhere"}


def host_checks(folder: Path) -> dict[str, bool]:
    document = folder / "bank.json"
    with webclient.Host(folder, PORT, **OPEN_TO_ALL) as first:
        checks = {"health answers without MVS": first.get("/health") == (200, '{"status":"ok"}'),
                  "listens on this computer only, whatever the environment says": first.sockets() == {f"127.0.0.1:{PORT}", f"[::1]:{PORT}"},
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
    own = [bank.perform({"as": "teller", "do": "submit", "ref": f"R{n}", "type": "deposit", "account": "0000001001", "amount": f"{n}.00", "text": "<b>&\"RENT'"}) for n in range(1, 24)]
    foreign = bank.perform({"as": "supervisor", "do": "submit", "ref": "S1", "type": "deposit", "account": "0000002001", "amount": "77.77"})
    bank.perform({"as": "operator", "do": "day", "date": "20261202"})
    paths = ["/", "/?q=ANNA", "/accounts/0000001001", "/accounts/0000001001/history", "/requests", f"/requests/{own[0]['number']}"]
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
        checks["text of a user is shown as text"] = page.field("text") == "<b>&\"RENT'" and "<b>" not in page.html
        first = teller.get("/accounts/0000001001/history")
        second = teller.get(first.links["next"])
        checks["a long history comes in pages"] = [len(p.table_rows("movements")) for p in (first, second)] == [20, 3] and "next" not in second.links
        checks["wrong input is an error of the user"] = [teller.get(p).status for p in ("/accounts/1/history?from=yesterday", "/accounts/1/history?page=0", "/nothing")] == [400, 400, 404]
        answer = urllib.request.urlopen(f"http://localhost:{PORT}/sign-in")
        checks["pages run no script and are not kept"] = "default-src 'none'" in answer.headers["Content-Security-Policy"] and "script-src" not in answer.headers["Content-Security-Policy"] and "no-store" in answer.headers["Cache-Control"]
        teller.post("/sign-out", teller.get("/"))
        checks["after signing out the pages are closed"] = teller.get("/").url.startswith("/sign-in")
    bank.close()
    return checks | {"stops cleanly": host.exit == 0}


def content(page: webclient.Page) -> str:
    """The page without its frame, which holds a new token every time."""
    return page.html[page.html.index("<main"):page.html.index("</main>")]


PARTS = {"host": host_checks, "pages": page_checks}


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
