"""Acceptance tests of the online banking pilot on KICKS (docs/online/POC.md A01-A14, plan 07 E01-E03, plan 08 V00-V03), through real 3270 sessions.

Usage: uv run scripts/onlinetest.py [main] [guards] [concurrent] [extract] [refresh] [access] [customer] [cash] [history] [status] [demo]     (default: all; resets the HERC02.OBANK.* test data)
main:       one user: navigation, inquiry, transfers, abends, dropped line, logoff, batch lock, posting, restart
guards:     invalid amounts, wrong dates and jobs run at the wrong moment (QA findings C1, H1, H2)
concurrent: two users at the same time (needs HERC01 in the Keychain as well, see scripts/tso.py)
extract:    an extract interrupted before and after it took the requests, and what it can leave behind (plan 07)
refresh:    OBDONE stopped at nine places: the online view stays closed until it has finished (plan 08)
access:     teller, supervisor and a user without rights (plan 10; needs HERC01)
customer:   customer search and account selection, also with many accounts (plan 12; needs HERC01)
history:    history, statement and exceptions compared with the batch reports, paging, rights (plan 14; needs HERC01)
demo:       the walkthrough of docs/online/PRESENTER.md, twice from fresh data with the same outcome (plan 16; needs HERC01)
status:     batch status and reconciliation report in every state of a day (plan 15; needs HERC01)
cash:       deposits and withdrawals, and requests recorded before they had a type (plan 13; needs HERC01)
Abends are forced with the KICKS debugger (KEDF, PF18), so the programs contain no test code. Expected results:
tests/online/EXPECTED.md. Evidence (screens, results.json): results/online/<time>/. Exit 0 all pass, 2 any failure.
"""
import argparse
import json
import re
import sys
import threading
import time
import traceback
from decimal import Decimal

import bank
import datasets
import obank
import tso
from mflib import chain, config, jobs, lock, online
from mflib.terminal import TerminalError

OUT = config.RESULTS / "online" / time.strftime("%Y%m%d-%H%M%S")
CLIST = f"{obank.CLIST}(OBANK)"
A, B, C, FROZEN = "0000001001", "0000001002", "0000002001", "0000003001"
RESULTS: list[dict] = []


def check(criterion: str, what: str, got, want) -> None:
    ok = got == want
    RESULTS.append({"criterion": criterion, "check": what, "ok": ok, "got": str(got), "want": str(want)})
    print(f"  {'PASS' if ok else 'FAIL'} {criterion} {what}" + ("" if ok else f"\n       got  {got}\n       want {want}"))


def shows(criterion: str, what: str, screen: str, *texts: str) -> None:
    """Every text appears on the screen (runs of blanks compared as one)."""
    flat = re.sub(r"\s+", " ", screen)
    check(criterion, what, [t for t in texts if t in flat], list(texts))


# --- the application, as a user operates it ---

def session(**options) -> online.Session:
    return online.Session(evidence=OUT, **options)


def start(s: online.Session) -> str:
    return s.start_kicks(CLIST, "MAIN MENU")


def menu(s: online.Session, option: str, request: str = "") -> str:
    s.fill(option, request)
    return s.key("Enter()")


def inquiry(s: online.Session, account: str) -> str:
    menu(s, "1")
    s.fill(account)
    s.key("Enter()")
    screen = s.snap(f"inquiry-{account}")
    s.key("PF(3)")
    return screen


def request_id(screen: str) -> str:
    return re.search(r"REQUEST ID[ .]+(ON\d{10})", screen).group(1)


def transfer(s: online.Session, source: str, target: str, amount: str, text: str) -> tuple[str, str]:
    """New transfer from the menu; returns (request id, answer screen) and stays on that screen."""
    number = request_id(menu(s, "2"))
    s.fill(source, target, amount, text)
    s.key("Enter()")
    return number, s.snap(f"transfer-{number}")


def step_to(s: online.Session, status: str, command: str) -> None:
    """With KEDF on: continue to `status` of `command`."""
    for _ in range(60):
        screen = s.screen()
        if status in screen and f"EXEC KICKS {command}" in screen:
            return
        s.key("Enter()")
    raise TerminalError(f"KEDF never reached {status} {command}")


def hold_at(s: online.Session, number: str, request: tuple[str, ...], status: str) -> None:
    """Submit request `number` from the menu with the debugger on; the task stops at `status` of its WRITE."""
    s.leave_application()
    s.transaction("KEDF ON")
    s.key("Clear()")
    s.transaction("OBMN")
    for values in (("3", number), request):  # menu form, then transfer form
        release(s)
        s.fill(*values)
        s.key("Enter()")
    step_to(s, status, "REWRITE FILE(PENDING )")
    s.snap(f"kedf-{number}")


def release(s: online.Session) -> None:
    for _ in range(60):
        if "KICKS 1.5.0" not in s.screen():
            return
        s.key("Enter()")
    raise TerminalError("the debugger does not end")


def debugger_off(s: online.Session) -> None:
    s.leave_application()
    s.transaction("KEDF OFF")
    s.key("Clear()")
    s.transaction("OBMN")


def abend_at(s: online.Session, criterion: str, status: str, request: tuple[str, ...], option: str = "2") -> str:
    """Submit a new request and abend its task before or after the WRITE; returns the request id."""
    number = request_id(menu(s, option))
    s.key("PF(3)")
    hold_at(s, number, request, status)
    shows(criterion, f"task abended: {status}", s.key("PF(18)"),
          "Transaction Abend Code KEDF")
    s.snap(f"abend-{number}")
    debugger_off(s)
    return number


# --- the files, read by batch jobs that do not depend on the online programs ---

def report(job: str) -> str:
    run = jobs.submit_and_wait(obank.job_jcl(job, {}), 300)
    if jobs.exit_code(run):
        raise RuntimeError(jobs.describe(run))
    return open(chain.report_path(run)).read()


def requests() -> dict[str, str]:
    """Request id -> 'status from to amount [business date] [reason]' for every recorded request (I: only a number was issued)."""
    return request_lines("OBLIST")


def request_lines(job: str) -> dict[str, str]:
    """The recorded requests that OBLIST (PENDING) or OBARCL (the archive) lists."""
    lines = [line for line in report(job).splitlines() if line.startswith("ON") and line[13] != "I"]
    return {line[:12]: " ".join(line[13:63].split()) for line in lines}


def balances() -> dict[str, str]:
    """Account -> exact balance like '-75.00'."""
    found = re.findall(r"^(\d{10}) \d{8} \S+ ([+-]\d{11}\.\d\d)", report("BKDUMP"), re.M)
    return {account: str(Decimal(value)) for account, value in found}


def row(status: str, source: str, target: str, amount: str, *rest: str) -> str:
    return " ".join([status, source, target, f"{Decimal(amount):012.2f}", *rest])


# --- scenarios ---

REFUSED = [  # from, to, amount, message
    ("123", B, "1.00", "FROM ACCOUNT: TYPE 10 DIGITS."),
    (A, "", "1.00", "TO ACCOUNT: TYPE 10 DIGITS."),
    (A, A, "1.00", "FROM AND TO ACCOUNT MUST DIFFER."),
    (A, B, "12,50", "AMOUNT: TYPE IT LIKE 1250.00."),
    (A, B, "1.005", "AMOUNT: TYPE IT LIKE 1250.00."),
    (A, B, "0.00", "AMOUNT MUST BE MORE THAN 0."),
    (A, B, "50000.01", "AMOUNT MAY BE AT MOST 50000.00."),
    (A, B, "999999999999", "AMOUNT MAY BE AT MOST 50000.00."),
    (A, B, "100000000001", "AMOUNT MAY BE AT MOST 50000.00."),  # QA H2: high-order digits must not get lost
    (A, B, "100000000100", "AMOUNT MAY BE AT MOST 50000.00."),
    ("9999999999", B, "1.00", "YOU ARE NOT AUTHORIZED FOR THE FROM ACCOUNT."),
    (A, "9999999999", "1.00", "TO ACCOUNT NOT FOUND."),
    (FROZEN, B, "1.00", "YOU ARE NOT AUTHORIZED FOR THE FROM ACCOUNT."),
    (A, FROZEN, "1.00", "TO ACCOUNT IS NOT ACTIVE."),
]


def navigation_and_refusals(s: online.Session) -> None:
    shows("A01", "menu", start(s), "ONLINE BANKING PILOT - MAIN MENU")
    s.snap("menu")
    shows("A01", "wrong option", menu(s, "9"), "MAIN MENU", "OPTION")
    shows("A02", "inquiry 1001", inquiry(s, A), "CURRENT", "ACTIVE", "POSTED BALANCE . . 1,500.00",
          "OVERDRAFT LIMIT .. 500.00", "PENDING OUT. . . . 0.00", "PENDING IN . . . . 0.00")
    shows("A03", "unknown account", inquiry(s, "9999999999"), "NOT AUTHORIZED FOR THIS ACCOUNT")
    shows("A03", "account not numeric", inquiry(s, "12AB"), "TYPE A 10 DIGIT ACCOUNT NUMBER.")
    shows("A03", "unknown request id", menu(s, "3", "ON9999999999"), "NEVER ISSUED")
    shows("A03", "control record is not a request", menu(s, "3", "000000000000"), "NEVER ISSUED")
    menu(s, "2")
    for source, target, amount, message in REFUSED:
        s.fill(source or " ", target or " ", amount)
        shows("A05", message, s.key("Enter()"), message)
        s.snap("refused")
    s.key("PF(3)")


def dropped_line(ids: dict[str, str]) -> None:
    """R4: the line breaks at the moment of submission; the user reconnects and asks for the request id."""
    s = session().__enter__()
    start(s)
    number = ids["R4"] = request_id(menu(s, "2"))
    s.fill(A, B, "40.00", "R4 LINE DROPPED")
    s.t.do("Enter()")
    s.drop_line()
    s.t.close()
    time.sleep(3)
    with session(reconnect=True) as s:
        s.leave_application()
        s.transaction("OBMN")
        screen = menu(s, "3", number)
        s.snap("after-reconnect")
        print(f"       after reconnect: {'recorded' if 'IS RECORDED' in screen else 'not recorded'}")
        if "NOT RECORDED YET" in screen:
            s.fill(A, B, "40.00", "R4 LINE DROPPED")
            screen = s.key("Enter()")
        shows("A09", "outcome known after a dropped line", screen, "RECORDED", number, "PENDING")


def online_part(ids: dict[str, str]) -> None:
    with session() as s:
        navigation_and_refusals(s)
        ids["R1"], screen = transfer(s, A, B, "100.50", "R1 NORMAL")
        shows("A04", "confirmation", screen, "RECORDED. THE NEXT BATCH DAY POSTS IT.", ids["R1"], "PENDING", "100.50")
        s.key("PF(3)")
        shows("A02", "posted and pending shown apart", inquiry(s, A), "POSTED BALANCE . . 1,500.00",
              "PENDING OUT. . . . 100.50")
        shows("A06", "known id is shown, not submitted again", menu(s, "3", ids["R1"]), "THIS REQUEST IS RECORDED.")
        s.key("Enter()")
        s.key("PF(3)")
        ids["R2"] = abend_at(s, "A08", "ABOUT TO EXECUTE", (A, C, "20.00", "R2 ABEND BEFORE"))
        shows("A08", "no record after an abend before the write", menu(s, "3", ids["R2"]), "NOT RECORDED YET")
        s.fill(A, C, "20.00", "R2 ABEND BEFORE")
        shows("A08", "finished under the same id", s.key("Enter()"), "RECORDED. THE NEXT", ids["R2"])
        s.key("PF(3)")
        ids["R3"] = abend_at(s, "A09", "COMMAND EXECUTION COMPLETE", (B, A, "300.25", "R3 ABEND AFTER"))
        shows("A09", "record found after an abend after the write", menu(s, "3", ids["R3"]), "THIS REQUEST IS RECORDED.",
              "300.25")
        s.key("PF(3)")
    dropped_line(ids)
    with session() as s:
        start(s)
        shows("A10", "R1 still there after logoff and logon", menu(s, "3", ids["R1"]), "THIS REQUEST IS RECORDED.", "100.50")
        s.key("PF(3)")
        ids["R5"], _ = transfer(s, C, A, "5000.00", "R5 TOO LARGE")
        s.key("PF(3)")
        ids["R6"], _ = transfer(s, C, B, "120.00", "R6 FEE")
        batch_waits(s)
    check("A04", "each request exactly one record", requests(), {
        ids["R1"]: row("P", A, B, "100.50"), ids["R2"]: row("P", A, C, "20.00"), ids["R3"]: row("P", B, A, "300.25"),
        ids["R4"]: row("P", A, B, "40.00"), ids["R5"]: row("P", C, A, "5000.00"), ids["R6"]: row("P", C, B, "120.00")})
    check("A04", "no balance changed by the online programs", balances(), {A: "1500.00", B: "25000.00", C: "50.00", FROZEN: "1000.00"})


def hold_jcl(seconds: int) -> str:
    return (config.REPO / "tests" / "online" / "obhold.jcl").read_text().replace("{SECONDS}", str(seconds))


def batch_waits(s: online.Session) -> None:
    """A13: a batch job that needs the files waits for the online session; the session stays usable meanwhile."""
    done = {}

    def hold() -> None:
        done["code"] = jobs.exit_code(jobs.submit_and_wait(hold_jcl(1), 120))
        done["at"] = time.monotonic()

    job = threading.Thread(target=hold)
    job.start()
    time.sleep(12)
    check("A13", "batch job waits while a session has the files", done, {})
    s.key("PF(3)")
    shows("A13", "session still works", inquiry(s, C), "POSTED BALANCE . . 50.00")
    s.key("PF(3)")
    shows("A01", "PF3 on the menu ends KICKS", tso.to_ready(s.t), "READY")
    left = time.monotonic()
    job.join()
    check("A13", "batch job runs after the session ends", (done["code"], done["at"] > left), (0, True))


def online_refused() -> None:
    """A13: no session can start while a batch job has the files."""
    with session() as s:
        job = threading.Thread(target=lambda: jobs.submit_and_wait(hold_jcl(15), 120))
        job.start()
        time.sleep(6)
        screen = s.ready_command(f"EXEC '{CLIST}'")
        s.snap("closed")
        shows("A13", "online start refused during batch", screen, "ONLINE BANKING IS CLOSED")
        job.join()


def batch_part(ids: dict[str, str]) -> None:
    day1 = {A: "1639.75", B: "24960.25", C: "-75.00", FROZEN: "1000.00"}
    posted1 = {
        ids["R1"]: row("A", A, B, "100.50", "20261202"), ids["R2"]: row("A", A, C, "20.00", "20261202"),
        ids["R3"]: row("A", B, A, "300.25", "20261202"), ids["R4"]: row("A", A, B, "40.00", "20261202"),
        ids["R5"]: row("R", C, A, "5000.00", "20261202", "P03"), ids["R6"]: row("A", C, B, "120.00", "20261202")}
    check("A11", "day 20261202 completes", obank.day("20261202", False), jobs.OK)
    check("A11", "every request has its result and reason", requests(), posted1)
    check("A14", "balances after day 20261202", balances(), day1)
    check("A12", "same day again is refused", obank.day("20261202", False), jobs.FAILED)
    check("A12", "status job again changes nothing", (obank.run("OBDONE", "20261202"), requests()), (jobs.OK, posted1))
    check("A12", "balances unchanged by the repeats", balances(), day1)
    interrupted_day(ids, posted1)


def interrupted_day(ids: dict[str, str], posted: dict[str, str]) -> None:
    with session() as s:
        start(s)
        shows("A11", "user sees the rejection", menu(s, "3", ids["R5"]), "REJECTED", "NOT ENOUGH FUNDS")
        s.snap("rejected")
        s.key("PF(3)")
        shows("A02", "new balance shown", inquiry(s, A), "POSTED BALANCE . . 1,639.75", "PENDING OUT. . . . 0.00")
        ids["R7"], _ = transfer(s, B, C, "75.00", "R7 INTERRUPTED")
    for job in ("OBEXTR", "OBEXTR", "BKVAL", "BKBKUP", "BKPOST"):  # extract twice: allowed until BKBKUP
        check("A12", f"{job} before the interruption", obank.run(job, "20261203"), jobs.OK)
    with session() as s:
        start(s)
        shows("A12", "during the interruption: in batch", menu(s, "3", ids["R7"]), "IN BATCH")
        s.key("PF(3)")
        shows("A12", "during the interruption: old balance", inquiry(s, C), "POSTED BALANCE . . 75.00-",
              "PENDING IN . . . . 75.00")
        ids["R8"], _ = transfer(s, A, B, "10.00", "R8 DURING BATCH")
    check("A12", "restart completes", obank.day("20261203", True), jobs.OK)
    r7, r8 = {ids["R7"]: row("A", B, C, "75.00", "20261203")}, {ids["R8"]: row("P", A, B, "10.00")}
    check("A12", "R7 posted, R8 still pending", requests(), posted | r7 | r8)
    check("A14", "balances after the restart", balances(), {A: "1639.75", B: "24885.25", C: "0.00", FROZEN: "1000.00"})
    check("A12", "next day completes", obank.day("20261204", False), jobs.OK)
    check("A12", "R8 posted", requests(), posted | r7 | {ids["R8"]: row("A", A, B, "10.00", "20261204")})
    check("A14", "final balances", balances(), {A: "1629.75", B: "24895.25", C: "0.00", FROZEN: "1000.00"})


def main_scenario() -> None:
    ids: dict[str, str] = {}
    online_part(ids)
    online_refused()
    batch_part(ids)


def guards_scenario() -> None:
    """QA C1 and H1: operator mistakes around the batch day neither post a transfer twice nor block it."""
    with session() as s:
        navigation_and_refusals(s)
        first, _ = transfer(s, A, B, "10.00", "G1 WRONG DATE")
    check("A05", "refused transfers left no record", requests(), {first: row("P", A, B, "10.00")})
    obank.run("OBEXTR", "20261399")
    check("A12", "day completes after an extract for an impossible date", obank.day("20261202", False), jobs.OK)
    with session() as s:
        start(s)
        second, _ = transfer(s, A, B, "20.00", "G2 LATE STATUS JOB")
    posted = {first: row("A", A, B, "10.00", "20261202")}
    check("A12", "extract for the next day", obank.run("OBEXTR", "20261203"), jobs.OK)
    obank.run("OBDONE", "20261202")
    check("A12", "late status job leaves the next day's extract alone", requests(),
          posted | {second: row("E", A, B, "20.00", "20261203")})
    for job in ("BKVAL", "BKBKUP", "BKPOST", "BKINT", "BKREC", "BKEXC", "BKCOMIT"):
        obank.run(job, "20261203")
    check("A12", "status job", obank.run("OBDONE", "20261203"), jobs.OK)
    check("A12", "next day completes", obank.day("20261204", False), jobs.OK)
    check("A12", "both posted, each on its own day", requests(), posted | {second: row("A", A, B, "20.00", "20261203")})
    check("A14", "each posted once", balances(), {A: "1470.00", B: "25030.00", C: "50.00", FROZEN: "1000.00"})
    crossed_days(posted | {second: row("A", A, B, "20.00", "20261203")})


def crossed_days(posted: dict[str, str]) -> None:
    """QA N1 and N2: jobs of two days mixed up, refusals ignored, status job forgotten."""
    with session() as s:
        start(s)
        third, _ = transfer(s, A, B, "40.00", "N1 LATER DAY")
    for job, day in (("OBEXTR", "20261205"), ("BKVAL", "20261205"), ("OBEXTR", "20261206")):
        obank.run(job, day)
    run_batch_ignoring_errors("20261205")
    check("A12", "day completes after the extract of an earlier day was replaced", obank.day("20261206", False), jobs.OK)
    posted = posted | {third: row("A", A, B, "40.00", "20261206")}
    check("A12", "posted by the later day only", requests(), posted)
    check("A14", "posted once in spite of mixed days", balances(), {A: "1430.00", B: "25070.00", C: "50.00", FROZEN: "1000.00"})

    with session() as s:
        start(s)
        fourth, _ = transfer(s, A, B, "50.00", "N2 EARLIER DAY")
    for job in ("OBEXTR", "BKVAL"):
        obank.run(job, "20261208")
    with session() as s:
        start(s)
        fifth, _ = transfer(s, A, B, "60.00", "N2 NEW REQUEST")
    obank.run("OBEXTR", "20261207")
    run_batch_ignoring_errors("20261208")
    obank.run("OBDONE", "20261208")
    check("A12", "earlier day still completes", obank.day("20261207", False), jobs.OK)
    check("A12", "no request is stuck", requests(), posted | {fourth: row("A", A, B, "50.00", "20261207"),
                                                              fifth: row("A", A, B, "60.00", "20261207")})
    check("A14", "each posted once", balances(), {A: "1320.00", B: "25180.00", C: "50.00", FROZEN: "1000.00"})
    extract_and_batch_differ()


def extract_and_batch_differ() -> None:
    """QA R3-1: the extract is for one day, all batch jobs are for a later one."""
    with session() as s:
        start(s)
        number, _ = transfer(s, A, B, "70.00", "R3 WRONG DATE")
    obank.run("OBEXTR", "20261209")
    obank.run("BKVAL", "20261210")
    run_batch_ignoring_errors("20261210")
    obank.run("OBDONE", "20261210")
    check("A12", "next day completes after extract and batch had different dates", obank.day("20261211", False), jobs.OK)
    check("A12", "request posted, not stuck", requests().get(number), row("A", A, B, "70.00", "20261211"))
    check("A14", "posted once", balances(), {A: "1250.00", B: "25250.00", C: "50.00", FROZEN: "1000.00"})


def tran_in(*cards: str) -> None:
    """Replace the extract's output: simulates what an interrupted extract can leave behind."""
    jcl = (config.REPO / "tests" / "online" / "obtranin.jcl").read_text().replace("{CARDS}", "\n".join(cards))
    check("E02", f"simulated extract output of {len(cards)} cards", jobs.exit_code(jobs.submit_and_wait(jcl, 120)), jobs.OK)


def refused_to_open(what: str, day: str, differs_at: str) -> None:
    """The input passes validation, but the day cannot be opened, and the message names the first difference."""
    check("E02", f"{what}: BKVAL", obank.run("BKVAL", day), jobs.OK)
    job = jobs.submit_and_wait(obank.job_jcl("BKBKUP", {"DATE": day}), 120)
    named = [i.strip() for i in re.findall(r"INPUT AND EXTRACT DIFFER AT (.{12}): RUN", job.output.read_text())]
    check("E02", f"{what}: BKBKUP refused", (jobs.exit_code(job), named), (jobs.FAILED, [differs_at]))


def extract_scenario() -> None:
    """Plan 07: an interrupted extract neither loses nor repeats a request, and its input cannot open a day."""
    case = json.loads((config.REPO / "tests" / "online" / "extract.json").read_text())
    day = case["business_date"]
    with session() as s:
        start(s)
        first, _ = transfer(s, A, B, "10.00", "E1 INTERRUPTED")
        s.key("PF(3)")
        second, _ = transfer(s, A, B, "20.00", "E2 INTERRUPTED")
    pending = {first: row("P", A, B, "10.00"), second: row("P", A, B, "20.00")}
    taken = {first: row("E", A, B, "10.00", day), second: row("E", A, B, "20.00", day)}
    extract = obank.job_jcl("OBEXTR", {"DATE": day})
    output = f"//TRANOUT  DD DSN={obank.PREFIX}TRANIN,DISP=OLD"
    missing = extract.replace(output, output.replace("TRANIN", "NOSUCH"))
    check("E01", "extract stops before it changes anything (JCL error)", jobs.run_and_report(missing, 120), jobs.FAILED)
    check("E01", "both still pending", requests(), pending)
    no_space = extract.replace(output, "//TRANOUT  DD DSN=&&LOST,UNIT=SYSDA,SPACE=(TRK,0),\n"
                                       "//            DCB=(RECFM=FB,LRECL=80,BLKSIZE=800)")
    check("E01", "extract abends after both were taken (no space)", jobs.run_and_report(no_space, 120), jobs.FAILED)
    check("E01", "both taken, no output", requests(), taken)
    check("E03", "balances unchanged by the interruption", balances(), {A: "1500.00", B: "25000.00", C: "50.00", FROZEN: "1000.00"})
    for left in case["leftovers"]:
        if left["cards"]:
            tran_in(*left["cards"])
        refused_to_open(left["name"], day, left["differs_at"])
    check("E01", "extract again", obank.run("OBEXTR", day), jobs.OK)
    check("E01", "the same two requests, once", requests(), taken)
    for job in ("BKVAL", "BKBKUP"):
        check("E03", f"{job} after the repeated extract", obank.run(job, day), jobs.OK)
    check("E03", "extract refused once the day is open", obank.run("OBEXTR", day), jobs.FAILED)
    check("E03", "day completes", obank.day(day, True), jobs.OK)
    check("E03", "each has its result", requests(), {k: v.replace("E", "A", 1) for k, v in taken.items()})
    check("E03", "each posted once", balances(), {A: "1470.00", B: "25030.00", C: "50.00", FROZEN: "1000.00"})
    check("E03", "next day posts nothing again", obank.day("20261203", False), jobs.OK)
    check("E03", "balances after the next day", balances(), {A: "1470.00", B: "25030.00", C: "50.00", FROZEN: "1000.00"})


def stopped_at(stop: dict, jcl: str) -> None:
    """OBDONE ends in the intended step with the intended abend or return code."""
    last = jobs.submit_and_wait(jcl, 120).result.steps[-1]
    check("V01", f"OBDONE stops {stop['point']}", (last.step, last.abend or last.rc), (stop["step"], stop["ends"]))


def view_closed(what: str, account: str, number: str) -> None:
    """Menu, inquiry and request screen say why nothing is shown; no balance and no status appear."""
    closed = "CLOSED: BALANCES ARE BEING UPDATED"
    with session() as s:
        shows("V01", f"{what}: menu", start(s), closed)
        screen = inquiry(s, account)
        check("V01", f"{what}: inquiry shows no balance", (closed in screen, bool(re.search(r"\d\.\d\d", screen))), (True, False))
        screen = menu(s, "3", number)
        check("V01", f"{what}: no status of a request", (closed in screen, "POSTED" in screen), (True, False))
        shows("V01", f"{what}: no new transfer", menu(s, "2"), closed)
        shows("V01", f"{what}: no customer search", menu(s, "4"), closed)
        shows("V01", f"{what}: no history", menu(s, "7"), closed)
        s.key("PF(3)")


def refresh_scenario() -> None:
    """Plan 08: OBDONE stops at nine places; the view stays closed until a repeated OBDONE has finished."""
    day = "20261202"
    final = {A: "1490.00", B: "25010.00", C: "50.00", FROZEN: "1000.00"}
    good, bad = completed_day(day)
    posted = {good: row("A", A, B, "10.00", day), bad: row("R", C, B, "9000.00", day, "P03")}
    stops = broken_refreshes(day)
    for i, (stop, jcl) in enumerate(stops):
        if stop["point"] in PREPARATIONS:  # the stops before it have completed the copy
            PREPARATIONS[stop["point"]]()
        stopped_at(stop, jcl)
        view_closed(stop["point"], A, good)
        if i:  # the abend inside OBSTAT leaves PENDING open: the next OBDONE must cope with that by itself
            check("V01", f"{stop['point']}: requests", requests(), posted)
    next_day_refused(day, "20261203")
    for what in ("OBDONE again", "OBDONE once more"):
        check("V02", what, obank.run("OBDONE", day), jobs.OK)
        check("V02", f"{what}: requests", requests(), posted)
        check("V02", f"{what}: balances", balances(), final)
    stopped_at(*stops[-1])
    view_closed("a repeated OBDONE stops", A, good)
    check("V02", "OBDONE opens it again", obank.run("OBDONE", day), jobs.OK)
    for user in ("HERC02", "HERC01"):
        with session(user=user) as s:
            start(s)
            shows("V03", f"{user}: posted balance and day", inquiry(s, A), "1,490.00", "POSTED", f"AFTER BUSINESS DAY {day}")
            shows("V03", f"{user}: status", menu(s, "3", bad), "REJECTED", "NOT ENOUGH FUNDS")
            s.key("PF(3)")
    check("V03", "next day completes", obank.day("20261203", False), jobs.OK)
    check("V03", "balances after the next day", balances(), final)


def completed_day(day: str) -> tuple[str, str]:
    """One transfer that is posted and one that is rejected; the day is completed, OBDONE has not started."""
    with session() as s:
        start(s)
        good, _ = transfer(s, A, B, "10.00", "V1 POSTED")
        s.key("PF(3)")
        bad, _ = transfer(s, C, B, "9000.00", "V2 REJECTED")
    for job in ("OBEXTR", "BKVAL", "BKBKUP", "BKPOST", "BKINT", "BKREC", "BKEXC", "BKCOMIT"):
        check("V00", job, obank.run(job, day), jobs.OK)
    with session() as s:
        start(s)
        shows("V00", "day closed, OBDONE not started: old balance, in batch", inquiry(s, A), "1,500.00", "IN BATCH")
    return good, bad


def one_customer_only() -> None:
    jcl = obank.job_jcl("OBCUSIN", {}).replace("OUTDATASET(HERC02.OBANK.CUSTONL)", "OUTDATASET(HERC02.OBANK.CUSTONL) COUNT(1)")
    check("V01", "customer copy with one customer only", jobs.run_and_report(jcl, 120), jobs.OK)


def empty_history() -> None:
    whole = obank.job_jcl("OBRPTIN", {})
    jcl = whole[:whole.index("//STMT ")].replace("  DEFINE CLUSTER", "  DELETE HERC02.OBANK.REPORTS CLUSTER PURGE\n  DEFINE CLUSTER", 1)
    check("V01", "history without lines", jobs.run_and_report(jcl, 120), jobs.OK)


PREPARATIONS = {"customers incomplete but RC 0": one_customer_only, "history incomplete but RC 0": empty_history}


def broken_refreshes(day: str) -> list[tuple[dict, str]]:
    """Every stop of tests/online/refresh.json with an OBDONE that ends there."""
    done = obank.job_jcl("OBDONE", {"DATE": day})
    copy = "REPRO INFILE(ACCTMAST) OUTFILE(ACCTONL) REPLACE"
    lines = "REPRO INFILE(LINES) OUTFILE(REPORTS) REPLACE"
    customers = "REPRO INFILE(CUSTMAST) OUTFILE(CUSTONL) REPLACE"
    changes = {"inside OBSTAT": (f"{obank.PREFIX}WORK.VALREJ", f"{obank.PREFIX}TRANIN"),
               "between status and refresh": ("//REFRESH EXEC PGM=IDCAMS", "//REFRESH EXEC PGM=OBNOSUCH"),
               "during the refresh": (copy, f"{copy} COUNT(1)\n  REPRO INFILE(NOSUCH) OUTFILE(ACCTONL)"),
               "refresh incomplete but RC 0": (copy, f"{copy} COUNT(1)"),
               "customers incomplete but RC 0": (customers, f"{customers} COUNT(1)"),
               "before the history is published": ("PGM=OBPUB", "PGM=OBNOSUCH"),
               "between history and view": ("//LOAD    EXEC PGM=IDCAMS", "//LOAD    EXEC PGM=OBNOSUCH"),
               "history incomplete but RC 0": (lines, f"{lines} COUNT(1)"),
               "before the view is opened": ("PGM=OBVIEW", "PGM=OBNOSUCH")}
    stops = json.loads((config.REPO / "tests" / "online" / "refresh.json").read_text())["stops"]
    return [(stop, done.replace(*changes[stop["point"]])) for stop in stops]


def next_day_refused(day: str, following: str) -> None:
    """While the view of `day` is closed, the following day is neither extracted nor opened."""
    refused("OBEXTR", following, f"OBEXTR REFUSED: RUN OBDONE FOR {day}", jobs.RC_HIGH)
    check("V02", "validation for the next day", obank.run("BKVAL", following), jobs.OK)
    refused("BKBKUP", following, f"OBDAYCK REFUSED: RUN OBDONE FOR {day}", jobs.FAILED)


def refused(job: str, date: str, message: str, code: int) -> None:
    run = jobs.submit_and_wait(obank.job_jcl(job, {"DATE": date}), 120)
    check("V02", f"{job} for the next day refused", (jobs.exit_code(run), message in run.output.read_text()), (code, True))


def access_scenario() -> None:
    """Plan 10: the teller (HERC02) and the supervisor (HERC01) get what tests/online/access.json says; others get nothing."""
    case = json.loads((config.REPO / "tests" / "online" / "access.json").read_text())
    recorded = permitted_work(case)
    check("P05", "only the permitted requests exist", requests(), recorded)
    supervised = [line for line in report("OBLIST").splitlines() if line.startswith("ON") and line[118:126].strip() == "HERC01"]
    check("P05", "the list names the supervisor for the teller's request only", [line[:12] for line in supervised], list(recorded)[-1:])
    for wrong in case["wrong_lists"]:
        run = jobs.submit_and_wait(obank.job_jcl("OBACCES", {"ACCESS": "\n".join(wrong["cards"])}), 120)
        check("P05", f"access list refused: {wrong['what']}", "OBACCS REFUSED: WRONG CARD" in run.output.read_text(), True)
    with session() as s:
        start(s)
        shows("P05", "the old list still works", inquiry(s, C), "POSTED BALANCE . . 50.00")
    check("P05", "access list without the teller", obank.run("OBACCES", ACCESS="HERC01   S"), jobs.OK)
    before = last_number()
    user_without_rights()
    check("P05", "no number was issued to that user", last_number(), before)
    check("P05", "access list restored", obank.run("OBACCES"), jobs.OK)
    check("P05", "day completes", obank.day("20261202", False), jobs.OK)
    check("P05", "balances", balances(), case["balances_after_posting"])


def permitted_work(case: dict) -> dict[str, str]:
    """What both users may and may not do; returns the requests that must exist afterwards."""
    with session() as teller, session(user="HERC01") as supervisor:
        users = {"HERC02": teller, "HERC01": supervisor}
        for s in users.values():
            start(s)
        for q in case["inquiries"]:
            screen = " ".join(inquiry(users[q["user"]], q["account"]).split())
            check("P01", f"{q['user']} asks for {q['account']}", (q.get("shows", q.get("refused")) in screen, q.get("hides", "NOTHING") in screen), (True, False))
        for q in case["transfers_refused"]:
            menu(users[q["user"]], "2")
            users[q["user"]].fill(q["from"], q["to"], "1.00")
            shows("P02", f"{q['user']} transfers from {q['from']}", users[q["user"]].key("Enter()"), q["message"])
            users[q["user"]].key("PF(3)")
        first, second, third = case["transfers"]
        own, screen = transfer(teller, first["from"], first["to"], first["amount"], "P1 TELLER")
        shows("P02", "teller: transfer from an assigned account", screen, "RECORDED. THE NEXT", "BY HERC02")
        teller.key("PF(3)")
        other, screen = transfer(supervisor, second["from"], second["to"], second["amount"], "P2 SUPERVISOR")
        shows("P02", "supervisor: transfer", screen, "RECORDED. THE NEXT", "BY HERC01")
        supervisor.key("PF(3)")
        requests_of_others(teller, supervisor, own, other, *[q["message"] for q in case["requests_refused"]])
        left = finished_by_supervisor(teller, supervisor, third)
    return {number: row("P", t["from"], t["to"], t["amount"]) for number, t in zip((own, other, left), case["transfers"])}


def requests_of_others(teller: online.Session, supervisor: online.Session, own: str, other: str, recorded: str, number_only: str) -> None:
    screen = menu(teller, "3", other)
    check("P03", "teller: request of another user refused, nothing shown", (recorded in screen, "20.00" in screen), (True, False))
    shows("P03", "supervisor: request of the teller", menu(supervisor, "3", own), "THIS REQUEST IS RECORDED.", "10.00")
    supervisor.key("PF(3)")
    screen = inquiry(teller, A)
    check("P03", "teller: totals of all requests, lines of own ones only",
          ("PENDING IN . . . . 20.00" in " ".join(screen.split()), own in screen, other in screen), (True, True, False))
    screen = inquiry(supervisor, A)
    check("P03", "supervisor: all lines", (own in screen, other in screen), (True, True))
    reserved = request_id(menu(supervisor, "2"))  # a number of the supervisor, no transfer yet
    shows("P03", "teller: issued number of another user refused", menu(teller, "3", reserved), number_only)
    supervisor.key("PF(3)")


def finished_by_supervisor(teller: online.Session, supervisor: online.Session, request: dict[str, str]) -> str:
    left = request_id(menu(teller, "2"))
    teller.key("PF(3)")
    shows("P04", "supervisor: finishes a number of the teller", menu(supervisor, "3", left), "NOT RECORDED YET")
    supervisor.fill(request["from"], request["to"], request["amount"], "P3 FOR TELLER")
    named = ("BY HERC01", "RECORDED BY A SUPERVISOR. IT BELONGS TO HERC02")
    shows("P04", "recorded for the teller, by the supervisor", supervisor.key("Enter()"), "RECORDED. THE NEXT", *named)
    supervisor.key("PF(3)")
    shows("P04", "teller sees it as his own, with the supervisor's name", menu(teller, "3", left), "THIS REQUEST IS RECORDED.", request["amount"], *named)
    teller.key("PF(3)")
    return left


def last_number() -> str:
    return next(line for line in report("OBLIST").splitlines() if "LAST NUMBER ISSUED" in line)


def user_without_rights() -> None:
    refusal = "YOU ARE NOT AUTHORIZED FOR ONLINE BANKING"
    with session() as s:
        shows("P05", "user not in the list: refused on the menu", start(s), refusal)
        shows("P05", "and after a choice", menu(s, "1"), refusal)
        s.leave_application()
        s.transaction("OBIN")
        s.fill(A)
        screen = s.key("Enter()")
        check("P05", "OBIN typed directly: refused, no balance", ("NOT AUTHORIZED FOR THIS ACCOUNT" in screen, "1,500.00" in screen), (True, False))
        s.leave_application()
        check("P05", "OBXF typed directly: no number issued", "ON00" in s.transaction("OBXF"), False)
        s.leave_application()
        check("P05", "OBCU typed directly: no search screen", "OBMCUS" in s.transaction("OBCU"), False)
        s.leave_application()
        s.transaction("OBMN")


def find_customer(s: online.Session, text: str, line: str = "") -> str:
    """Menu option 4, a search, and if wanted the choice of a line from its result."""
    menu(s, "4")
    s.fill(text)
    screen = s.key("Enter()")
    if line:
        s.fill("", line)
        screen = s.key("Enter()")
    return screen


def customer_scenario() -> None:
    """Plan 12: tests/online/customers.json, then a transfer from an account found that way, then many accounts."""
    case = json.loads((config.REPO / "tests" / "online" / "customers.json").read_text())
    with session() as teller, session(user="HERC01") as supervisor:
        users = {"HERC02": teller, "HERC01": supervisor}
        for s in users.values():
            start(s)
        for q in case["searches"] + case["selections"]:
            s = users[q["user"]]
            screen = " ".join(find_customer(s, q["text"], q.get("line", "")).split())
            s.snap(f"search-{q['user']}-{q['text']}-{q.get('line', '').strip()}")
            found = [text for text in q["shows"] if text in screen], [text for text in q.get("hides", []) if text in screen]
            check("C01", f"{q['user']} searches {q['text']} {q.get('line', '')}", found, (q["shows"], []))
            shows("C01", "PF3 leads to the menu", s.key("PF(3)"), "MAIN MENU")
        menu(teller, "4")
        shows("C02", "nothing typed", teller.key("Enter()"), "TYPE THE BEGINNING OF A NAME, OR A NUMBER.")
        shows("C02", "wrong key", teller.key("PF(5)"), "USE ENTER OR PF3.")
        teller.fill("anna")
        shows("C02", "small letters", teller.key("Enter()"), "0000001001")
        teller.key("PF(3)")
        number, screen = transfer(teller, A, B, "10.00", "C3 TRANSFER")
        shows("C03", "a transfer as before", screen, "RECORDED. THE NEXT")
        teller.key("PF(3)")
        shows("C03", "pending in the inquiry opened from the search", find_customer(teller, "ANNA", "1"), "PENDING OUT. . . . 10.00", number)
    check("C03", "day completes", obank.day("20261202", False), jobs.OK)
    check("C03", "balances", balances(), {A: "1490.00", B: "25010.00", C: "50.00", FROZEN: "1000.00"})
    many_accounts(case["many"], case["accounts_searched_at_most"])


def many_accounts(case: dict, most: int) -> None:
    accounts_loaded(most)
    seconds = {(q["user"], q["text"]): long_search(q) for q in case["searches"]}
    teller = [seconds["HERC02", text] for text in ("ANNA", "CARA", "NOBODY")]  # ANNA fits hundreds of accounts he may not see
    check("C04", f"the time tells a teller nothing about hidden customers {teller}", max(teller) - min(teller) < 0.5, True)
    with session(user="HERC01") as s:
        start(s)
        shows("C04", "the last line can be chosen", find_customer(s, "CARA", "10"), "ACCOUNT INQUIRY", "0000004008")
        s.key("PF(3)")
        shows("C04", "there is no line 11", find_customer(s, "CARA", "11"), "TYPE A NUMBER FROM THE LIST", "0000004008")
    accounts_loaded(most + 1)
    for q in case["one_more"]:
        long_search(q)


def accounts_loaded(count: int) -> None:
    """Fresh data as tests/online/customers.json, "many", describes it."""
    base = (obank.BASE / "accounts.txt").read_text().splitlines()
    pattern = next(line for line in base if line.startswith(A))
    added = count - len(base)
    owners = [3] * 9 + [1 + i % 2 for i in range(added - 10)] + [9]
    lines = [f"{4000 + i:010d}{owner:08d}{pattern[18:]}" for i, owner in enumerate(owners)]
    lines[-1] = lines[-1][:19] + "C" + lines[-1][20:]
    OUT.mkdir(parents=True, exist_ok=True)
    accounts, customers = OUT / f"accounts-{count}.txt", OUT / "customers.txt"
    accounts.write_text("\n".join(base + lines) + "\n")
    names = (obank.BASE / "customers.txt").read_text()
    customers.write_text(names.replace("100000002ABEN SYNTHETIC", "100000002XANNABEL OTHER"))
    check("C04", f"{count} accounts loaded", obank.reset(accounts, customers=customers), jobs.OK)


def long_search(q: dict) -> float:
    """One search with many accounts; returns its seconds."""
    with session(user=q["user"]) as s:
        start(s)
        menu(s, "4")
        s.fill(q["text"])
        began = time.monotonic()
        screen = s.key("Enter()")
        seconds = time.monotonic() - began
        s.snap(f"many-{q['user']}-{q['text']}")
    what = f"{q['user']} searches {q['text']}"
    print(f"  {what}: {seconds:.2f} s")
    lines = re.findall(r"^ *\d+ \d{8} .{30} \d{10} ", screen, re.M)
    shows("C04", what, screen, *q["shows"])
    check("C04", f"{what}: lines, nothing hidden shown, below 2.5 s", (len(lines), [t for t in q.get("hides", []) if t in screen], seconds < 2.5), (q["lines"], [], True))
    return seconds


def cash_scenario() -> None:
    """Plan 13: tests/online/cash.json. The day is interrupted after posting and restarted; then a request of before plan 13 is converted."""
    case = json.loads((config.REPO / "tests" / "online" / "cash.json").read_text())
    for user in ("HERC02", "HERC01"):
        with session(user=user) as s:
            start(s)
            for q in (q for q in case["refused"] if q["user"] == user):
                menu(s, q["option"])
                s.fill(q["account"], q["amount"])
                shows("D01", f"{user} option {q['option']}: {q['message']}", s.key("Enter()"), q["message"])
                s.key("PF(3)")
    ids = cash_recorded(case)
    everything = [*case["requests"], *case["interrupted"], *case["supervisor"]]
    check("D02", "all are pending", requests(), {n: cash_row("P", q) for n, q in zip(ids, everything)})
    check("D02", "each has its type", types(), dict(zip(ids, (q["type"] for q in everything))))
    for job in ("OBEXTR", "BKVAL", "BKBKUP", "BKPOST"):
        check("D03", f"{job} before the interruption", obank.run(job, "20261202"), jobs.OK)
    check("D03", "restart completes", obank.day("20261202", True), jobs.OK)
    finished = {n: cash_row(q.get("result", "A"), q, "20261202", *([q["reason"]] if "reason" in q else [])) for n, q in zip(ids, everything)}
    check("D03", "each posted once or rejected", requests(), finished)
    check("D03", "balances", balances(), case["balances"])
    with session() as s:
        start(s)
        shows("D03", "new balance shown", inquiry(s, A), "POSTED BALANCE . . 1,575.00", "PENDING IN . . . . 0.00")
        shows("D03", "the rejection is traceable", menu(s, "3", ids[2]), "WITHDRAWAL", "REJECTED", "NOT ENOUGH FUNDS")
        s.snap("cash-rejected")
    old_transfer(finished, case["balances_after_old_transfer"])


def cash_row(status: str, q: dict, *rest: str) -> str:
    return " ".join([status, q["account"], f"{Decimal(q['amount']):012.2f}", *rest])


def types(job: str = "OBLIST") -> dict[str, str]:
    return {line[:12]: line[127:130].strip() for line in report(job).splitlines() if line.startswith("ON") and line[13] != "I"}


def cash_recorded(case: dict) -> list[str]:
    """Record the requests of the case, ask again for each, and break two submissions; returns their numbers."""
    ids = []
    with session() as s:
        start(s)
        for q in case["requests"]:
            number = request_id(menu(s, q["option"]))
            s.fill(q["account"], q["amount"], "D " + q["type"])
            shows("D02", q["name"], s.key("Enter()"), "RECORDED. THE NEXT", number, "PENDING", f"{Decimal(q['amount']):,.2f}", *q["shows"])
            s.snap(f"cash-{q['type']}-{number}")
            s.key("PF(3)")
            shows("D02", f"{q['name']}: found again under its number", menu(s, "3", number), "THIS REQUEST IS RECORDED.", *q["shows"])
            s.key("PF(3)")
            ids.append(number)
        shows("D02", "pending in and out", inquiry(s, A), *case["pending_of_1001"], "CASH")
        for q in case["interrupted"]:
            request = (q["account"], q["amount"], "D BROKEN")
            number = abend_at(s, "D04", q["at"], request, q["option"])
            screen = menu(s, "3", number)
            shows("D04", f"after the abend at {q['at']}", screen, "THIS REQUEST IS RECORDED." if q["recorded"] else "NOT RECORDED YET.")
            if not q["recorded"]:
                s.fill(*request)
                shows("D04", "finished under the same number", s.key("Enter()"), "RECORDED. THE NEXT", number, "WITHDRAWAL")
            s.key("PF(3)")
            ids.append(number)
        return ids + supervisor_cash(s, *case["supervisor"])


def supervisor_cash(teller: online.Session, shared: dict, own: dict) -> list[str]:
    """The supervisor records under the teller's number, while the teller has the same form open; then a request of his own."""
    form = (shared["account"], shared["amount"], "D SHARED")
    number = request_id(menu(teller, shared["option"]))
    with session(user="HERC01") as s:
        start(s)
        shows("D02", "supervisor opens the teller's number", menu(s, "3", number), "NOT RECORDED YET.", "WITHDRAWAL")
        s.fill(*form)
        shows("D02", shared["name"], s.key("Enter()"), "RECORDED. THE NEXT", number, "1,050.00")
        s.key("PF(3)")
        teller.fill(*form)
        shows("D02", "the same request sent twice is recorded once", teller.key("Enter()"), "ALREADY RECORDED BEFORE. NOT RECORDED AGAIN.", number)
        teller.key("PF(3)")
        second = request_id(menu(s, own["option"]))
        s.fill(own["account"], own["amount"], "D OWN")
        shows("D02", own["name"], s.key("Enter()"), "RECORDED. THE NEXT", second, "DEPOSIT")
    shows("D02", "a teller does not see the supervisor's request", menu(teller, "3", second), "BELONGS TO ANOTHER USER")
    return [number, second]


def history_scenario() -> None:
    """Plan 14: tests/online/history.json. Three days, the last one a month end; every line is compared with the batch's own report."""
    case = json.loads((config.REPO / "tests" / "online" / "history.json").read_text())
    first, second, third = case["days"]
    with session() as s:
        start(s)
        shows("H1", "nothing yet", look(s, A), "NO HISTORY.", "LAST DAY NONE")
        transfer(s, A, B, "100.50", "H1 FIRST")
        s.key("PF(3)")
        menu(s, "6")
        s.fill(C, "1050.01", "H1 REJECTED")
        s.key("Enter()")
    with session(user="HERC01") as s:
        start(s)
        menu(s, "6")
        s.fill(C, "9000.00", "H1 REJECTED")
        s.key("Enter()")
    check("H1", "first day", obank.day(first, False), jobs.OK)
    generated("H1", "0000020P")
    check("H1", "second day", obank.day(second, False), jobs.OK)
    with session() as s:
        start(s)
        shows("H3", "no month end yet", look(s, A, "S"), "NO STATEMENT.")
    check("H1", "third day, a month end", obank.day(third, False), jobs.OK)
    before = (requests(), balances())
    teller_reads(case, first)
    supervisor_reads(case)
    check("H5", "looking changed nothing", (requests(), balances()), before)
    larger_history()


def status_scenario() -> None:
    """Plan 15: tests/online/status.json. One day stops in posting and is restarted, the next one stops before and during publishing."""
    case = json.loads((config.REPO / "tests" / "online" / "status.json").read_text())
    first, second = "20261202", "20261203"
    batch_status(case, "nothing yet")
    with session() as s:
        start(s)
        shows("B02", "not for a teller", menu(s, "8"), "ONLY A SUPERVISOR MAY SEE THE BATCH STATUS.", "MAIN MENU")
        shows("B02", "no reconciliation for a teller", look(s, A, "R"), "ONLY A SUPERVISOR MAY SEE THIS REPORT.")
        transfer(s, A, B, "10.00", "B1 POSTED")
    batch_steps(first, "OBEXTR", "BKVAL", "BKBKUP")
    broken = obank.job_jcl("BKPOST", {"DATE": first}).replace("//POST    EXEC PGM=BKPOST", "//POST    EXEC PGM=OBNOSUCH")
    check("B01", "posting stops", jobs.submit_and_wait(broken, 120).result.steps[-1].abend, "S806")
    batch_status(case, "posting stopped")
    check("B01", "commit is refused, its step does not run", obank.run("BKCOMIT", first), jobs.FAILED)
    batch_status(case, "commit refused")
    check("B01", "restart completes", obank.day(first, True), jobs.OK)
    batch_status(case, "restarted")
    check("B01", "balances", balances(), case["balances"])
    batch_steps(second, "OBEXTR", "BKVAL", "BKBKUP", "BKPOST", "BKINT", "BKREC", "BKEXC")
    batch_status(case, "reconciled, not closed")
    batch_steps(second, "BKCOMIT")
    batch_status(case, "closed, not published")
    stopped_at(*broken_refreshes(second)[-1])
    batch_status(case, "publishing stopped")
    batch_steps(second, "OBDONE")
    batch_status(case, "published")
    check("B01", "balances after the second day", balances(), case["balances"])
    month_end(case, "20261231")
    check("B01", "the next month end", obank.day("20270131", False), jobs.OK)
    check("B01", "balances after the next month end", balances(), case["after_the_next_month_end"])
    with session(user="HERC01") as s:
        start(s)
        printed = [line.rstrip() for line in kept_report("BKREC") if line.strip()]
        check("B03", "reconciliation of the last day, listed first, is that of the batch", listed(look(s, A, "R"))[:len(printed)], printed)
        shows("B03", "reconciliation of an earlier day", look(s, A, "R", first), f"BUSINESS DATE {first}", "PASS")
        shows("B03", "statement of the newest month first", look(s, B, "S"), "PERIOD 202701")
        shows("B03", "statement of the month before", look(s, B, "S", "202612"), "PERIOD 202612", "OPENING BALANCE")


def month_end(case: dict, day: str) -> None:
    """The states that a day passes between its jobs, and those of an interest and a restore that stop."""
    batch_steps(day, "OBEXTR", "BKVAL", "BKBKUP")
    batch_status(case, "opened")
    batch_steps(day, "BKPOST")
    batch_status(case, "posted")
    for job, step, state in (("BKINT", "INT     EXEC PGM=BKINT", "interest stopped"), ("BKREST", "RESTORE EXEC PGM=IDCAMS", "restore stopped")):
        broken = obank.job_jcl(job, {"DATE": day}).replace(f"//{step}", f"//{step[:8]}EXEC PGM=OBNOSUCH")
        check("B01", state, "S806" in [found.abend for found in jobs.submit_and_wait(broken, 120).result.steps], True)
        batch_status(case, state)
    batch_steps(day, "BKREST", "BKPOST", "BKINT", "BKREC", "BKEXC", "BKSTM")
    batch_status(case, "month end, not closed")
    batch_steps(day, "BKCOMIT", "OBDONE")
    batch_status(case, "month end published")
    check("B01", "balances after the month end", balances(), case["after_the_month_end"])


def demo_scenario() -> None:
    """Plan 16: tests/online/demo.json, played twice. The second run starts from fresh data again and must end the same.
    On the normal MVS the first reset (run_scenarios) already needed --confirm, so the second one is not a new decision."""
    case = json.loads((config.REPO / "tests" / "online" / "demo.json").read_text())
    outcomes = [walkthrough(case, "run 1")]
    check("W02", "fresh data for the second run", obank.reset(obank.BASE / "accounts.txt", True), jobs.OK)
    outcomes.append(walkthrough(case, "run 2"))
    check("W02", "both runs end the same", outcomes[1], outcomes[0])


def walkthrough(case: dict, run: str) -> tuple:
    """The presenter's steps 2 to 10; returns balances and requests at the end."""
    with session() as s:
        shows("W01", f"{run}: menu", start(s), "MAIN MENU")
        menu(s, "4")
        s.fill("ANNA")
        shows("W01", f"{run}: customer found", s.key("Enter()"), "ANNA EXAMPLE", A, B)
        s.key("PF(3)")
        shows("W01", f"{run}: account", inquiry(s, A), "POSTED BALANCE . . 1,500.00")
        shows("W01", f"{run}: account of another customer", inquiry(s, FROZEN), "YOU ARE NOT AUTHORIZED FOR THIS ACCOUNT.")
        for option, account, amount, text in (("5", A, "100.00", "DEMO DEPOSIT"), ("6", A, "25.00", "DEMO WITHDRAWAL"), ("6", C, "5000.00", "DEMO TOO MUCH")):
            menu(s, option)
            s.fill(account, amount, text)
            shows("W01", f"{run}: {text} recorded", s.key("Enter()"), "PENDING")
            s.key("PF(3)")
        transfer(s, A, B, "100.50", "DEMO TRANSFER")
        s.key("PF(3)")
        shows("W01", f"{run}: pending, balance unchanged", inquiry(s, A), *case["pending_of_1001"])
    check("W01", f"{run}: batch day", obank.day(case["day"], False), jobs.OK)
    with session() as s:  # logged on again: everything is still there
        start(s)
        lines = [line.split() for line in listed(look(s, A))]
        check("W01", f"{run}: history", [[line[1], amount] for line, (_, amount) in zip(lines, case["history_of_1001"]) if amount in " ".join(line)], case["history_of_1001"])
        shows("W01", f"{run}: rejected request", look(s, C), "REJECTED P03", "NO FUNDS")
        shows("W01", f"{run}: statement", look(s, B, "S"), "CLOSING BALANCE", case["closing_of_1002"])
    with session(user="HERC01") as s:
        start(s)
        shows("W01", f"{run}: supervisor sees the batch status", menu(s, "8"), f"LAST COMPLETED DAY . . {case['day']}", "READY FOR THE NEXT DAY")
        s.key("PF(3)")
        shows("W01", f"{run}: reconciliation", look(s, A, "R"), "BR-R01 BALANCES PASS")
        shows("W01", f"{run}: supervisor sees every account", inquiry(s, FROZEN), "1,000.00")
    check("W01", f"{run}: balances", balances(), case["balances"])
    return balances(), requests()


def batch_steps(day: str, *names: str) -> None:
    for name in names:
        check("B00", f"{name} {day}", obank.run(name, day), jobs.OK)


def batch_status(case: dict, state: str) -> None:
    """The screen shows the state, twice in one session, and the dates and stage of the control record itself."""
    record = bank_control()
    with session(user="HERC01") as s:
        start(s)
        screen = menu(s, "8")
        s.snap(f"status-{state.replace(' ', '-').replace(',', '')}")
        shows("B01", state, screen, *case["states"][state])
        last, in_progress = (record[:8].replace("00000000", "NONE"), record[8:16].strip() or "NONE")
        shows("B01", f"{state}: as in the control record", screen, f"LAST COMPLETED DAY . . {last}", f"DAY IN PROGRESS. . . . {in_progress}")
        s.key("PF(3)")
        check("B01", f"{state}: the same when asked again", menu(s, "8"), screen)
        s.key("PF(3)")


def bank_control() -> str:
    """The control record of the batch, printed by a utility and not by our own programs."""
    return jobs.submit_and_wait(datasets.show_jcl(f"{obank.PREFIX}SYSCTL"), 120).job.report.splitlines()[0]


def look(s: online.Session, account: str, kind: str = "H", date: str = "") -> str:
    menu(s, "7")
    s.fill(account, kind, date)
    screen = s.key("Enter()")
    s.snap(f"history-{account}-{kind}{date}")
    return screen if s.key("PF(3)") else screen


def listed(screen: str) -> list[str]:
    """The 15 lines of the list, without those that are blank."""
    return [line[1:79].rstrip() for line in screen.splitlines()[5:20] if line.strip()]


def kept_report(job: str, day: str = "") -> list[str]:
    """The last report that this batch job printed (of `day`)."""
    newest_first = sorted(config.JOBS_DIR.glob(f"{job}-*.report.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    return next(text for text in (p.read_text() for p in newest_first) if day in text).splitlines()


def statement_of(account: str) -> list[str]:
    """The account's statement as BKSTM printed it, in the layout of the screen: without sequence number and the last 4 characters of the text."""
    report = kept_report("BKSTM")
    period, begin = report[0][25:31], next(i for i, line in enumerate(report) if line.startswith(f"STATEMENT ACCOUNT {account}"))
    end = next(i for i in range(begin, len(report)) if report[i].startswith("CLOSING BALANCE"))
    lines = [f"{report[begin]:<46}  PERIOD {period}"]
    for line in (f"{line:<91}" for line in report[begin + 1:end + 1]):
        if line[:8].isdigit():
            line = f"{line[:8]} {line[16:19]} {line[20:32]} {line[33:53]}{line[58:73]}{line[74:91]}"
        elif "BALANCE" in line[:15]:
            line = line[:61] + line[74:]
        lines.append(line.rstrip())
    return [line for line in lines if line]


def exceptions_of(day: str) -> list[str]:
    report = [f"{line:<120}" for line in kept_report("BKEXC", f"BUSINESS DATE {day}")]
    return [(f"{line[:29]}{line[37:49]} {line[49:57]} {line[57:60]} {line[60:70]} {line[80:91]}" if line[30:36].isdigit() else line[:78]).rstrip()
            for line in report if line.strip()]


def all_pages(s: online.Session, account: str, kind: str) -> list[str]:
    menu(s, "7")
    s.fill(account, kind)
    page = s.key("Enter()")
    lines = listed(page)
    while "MORE: PF8." in page:
        page = s.key("PF(8)")
        lines += listed(page)
    s.key("PF(3)")
    return lines


def teller_reads(case: dict, first: str) -> None:
    with session() as s:
        start(s)
        shows("H2", "account not assigned", look(s, FROZEN), "YOU ARE NOT AUTHORIZED FOR THIS ACCOUNT.")
        shows("H2", "exceptions are not for a teller", look(s, A, "X"), "ONLY A SUPERVISOR MAY SEE")
        shows("H2", "unknown list", look(s, A, "Q"), "LIST: TYPE H, S, R OR X.")
        shows("H2", "wrong date", look(s, A, "H", "2026AB"), "FROM DATE: TYPE")
        page = look(s, A)
        lines = listed(page)
        check("H1", "page 1: 15 lines, the newest day", (len(lines), {line[:12] for line in lines}, "MORE: PF8." in page), (15, {"20261203 XFI"}, True))
        menu(s, "7")
        s.fill(A)
        s.key("Enter()")
        page = s.key("PF(8)")
        s.snap("history-page-2")
        rest = listed(page)
        check("H1", "page 2: the rest", (len(rest), rest[-1].split(), "END OF THE LIST." in page),
              (case["movements"][A]["on_page_2"], [first, "XFO", rest[-1].split()[2], "H1", "FIRST", "-", "100.50", "1,399.50"], True))
        check("H1", "balance after the last transfer", rest[-2].split()[-2:], ["1.00", "1,419.50"])
        check("H1", "back to page 1", listed(s.key("PF(7)")), lines)
        s.key("PF(3)")
        check("H1", "from a date and back", listed(look(s, A, "H", first)), rest[-1:])
        interest = listed(look(s, B))[0].split()
        check("H1", "interest of the month end", (interest[:2], interest[-2:]), (["20261231", "INT"], ["5.15", "25,085.65"]))
        refused_lines = listed(look(s, C))
        check("H4", "teller: only the own rejected request", [line.split()[3:] for line in refused_lines], [["REJECTED", "P03", "1,050.01", "NO", "FUNDS"]])
        for account in (A, B, C):
            statement = statement_of(account)
            check("H3", f"statement of {account} is that of the batch", all_pages(s, account, "S"), statement)
            history = [line for line in all_pages(s, account, "H") if "REJECTED" not in line]
            check("H3", f"history of {account}: every line is one of the statement", sorted(history), sorted(line for line in statement if line[:8].isdigit()))
        shows("H3", "a month without a statement", look(s, A, "S", "202611"), "NO STATEMENT.")


def supervisor_reads(case: dict) -> None:
    with session(user="HERC01") as s:
        start(s)
        check("H4", "supervisor: both rejected requests", [line.split()[5] for line in listed(look(s, C))], case["rejected_of_2001"]["HERC01"])
        shows("H1", "account without movements", look(s, FROZEN), "NO HISTORY.")
        for day in case["days"]:
            batch = exceptions_of(day)
            check("H3", f"exceptions of {day} are those of the batch", listed(look(s, A, "X", day))[:len(batch)], batch)
        first_day = listed(look(s, A, "X", case["days"][0]))
        check("H4", "exceptions of an earlier day", ([line.split()[-1] for line in first_day[1:3]], first_day[-1].split()), (["00000105001", "00000900000"], ["TOTAL", "EXCEPTIONS", "2"]))


def larger_history() -> None:
    """OBRPTX copies all lines to a larger file; stopped between delete and rename, OBRPTR finishes it."""
    def lines() -> list[str]:
        with session() as s:
            start(s)
            return all_pages(s, A, "H")
    before, whole = lines(), obank.job_jcl("OBRPTX", {})
    check("H6", "a larger file", jobs.run_and_report(whole, 300), jobs.OK)
    check("H6", "the same lines", lines(), before)
    stopped = whole.replace("ALTER HERC02.OBANK.RPTNEW NEWNAME(HERC02.OBANK.REPORTS)", "LISTCAT ENTRIES(HERC02.OBANK.RPTNEW)")
    check("H6", "stopped before the new name", jobs.run_and_report(stopped, 300), jobs.OK)
    check("H6", "OBRPTR gives it", obank.run("OBRPTR"), jobs.OK)
    check("H6", "still the same lines", lines(), before)


def generated(criterion: str, card: str) -> None:
    """Requests of 1.00 from 1002 to 1001 written by the generator OBVOLG; `card`: count, status, day, type."""
    source = (config.REPO / "tests/online/OBVOLG.cbl").read_text()
    build = bank.build_jcl("OBVOLG", source, obank.copybooks(["PENDREC"]), obank.LOADLIB)
    check(criterion, "generator built", jobs.run_and_report(build, 300), jobs.OK)
    jcl = (config.REPO / "tests/online/obvol.jcl").read_text().replace("{COUNT}A20261201", card)
    check(criterion, "requests generated", jobs.run_and_report(jcl, 300), jobs.OK)


def old_transfer(finished: dict[str, str], after: dict[str, str]) -> None:
    """A request without a type stops the extract; OBTYPE makes it a transfer, once."""
    old = "ON5000000001"
    generated("D05", "0000001P        OLD")
    jcl = (config.REPO / "tests/online/obvol.jcl").read_text().replace("{COUNT}A20261201", "0000002A20261101OLD")
    archived = jcl.replace("OBANK.PENDING", "OBANK.PENDARC")
    check("D05", "two more in the archive", jobs.run_and_report(archived, 300), jobs.OK)
    with session(user="HERC01") as s:
        start(s)
        shows("D05", "not shown as another type", menu(s, "3", old), "THIS REQUEST HAS NO TYPE")
    refused("OBEXTR", "20261203", "OBEXTR REFUSED: REQUESTS WITHOUT A TYPE", jobs.RC_HIGH)
    whole = obank.job_jcl("OBTYPE", {})
    stopped = whole.replace("//CURRENT EXEC PGM=OBTYPE", "//CURRENT EXEC PGM=OBNOSUCH")
    check("D05", "OBTYPE stopped after the archive", jobs.run_and_report(stopped, 300), jobs.FAILED)
    refused("OBEXTR", "20261203", "OBEXTR REFUSED: REQUESTS WITHOUT A TYPE", jobs.RC_HIGH)
    for what, changed in (("repeated", ["0000000", "0000001"]), ("again", ["0000000", "0000000"])):
        run = jobs.submit_and_wait(whole, 300)
        check("D05", f"OBTYPE {what}", (jobs.exit_code(run), re.findall(r"OBTYPE CHANGED (\d+)", run.output.read_text())), (jobs.OK, changed))
    check("D05", "it is a transfer now", types().get(old), "XFR")
    check("D05", "those in the archive too", types("OBARCL"), {old: "XFR", "ON5000000002": "XFR"})
    check("D05", "day 20261203 completes", obank.day("20261203", False), jobs.OK)
    check("D05", "posted, the others unchanged", requests(), finished | {old: row("A", B, A, "1.00", "20261203")})
    check("D05", "balances", balances(), after)


def run_batch_ignoring_errors(day: str) -> None:
    for job in ("BKBKUP", "BKPOST", "BKINT", "BKREC", "BKEXC", "BKCOMIT"):
        obank.run(job, day)


def run_together(*actions) -> None:
    threads = [threading.Thread(target=action) for action in actions]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def concurrent_scenario() -> None:
    """A07: two users submit at the same time; then both submit the same request id."""
    first, second = session(), session(user="HERC01")
    with first, second:
        start(first)
        start(second)
        made: list[tuple[str, str]] = []
        barrier = threading.Barrier(2)

        def submit(s: online.Session, base: int) -> None:
            barrier.wait()
            for i in range(1, 6):
                made.append(transfer(s, B, A, f"{base}.0{i}", f"{s.user} NUMBER {i}"))
                s.key("PF(3)")

        run_together(lambda: submit(first, 1), lambda: submit(second, 2))
        check("A07", "ten confirmations with ten different ids",
              (len({n for n, _ in made}), all("RECORDED. THE NEXT" in screen for _, screen in made)), (10, True))
        same_id_twice(first, second)
        same_id_held_before_write(first, second)
    amounts = sorted(value.split()[-1] for value in requests().values())
    want = [f"{base}.0{i}" for base in (1, 2) for i in range(1, 6)] + ["3.00", "4.00"]
    check("A07", "twelve records, none lost or duplicated", amounts, sorted(f"{Decimal(w):012.2f}" for w in want))
    check("A07", "day completes", obank.day("20261202", False), jobs.OK)
    check("A14", "balances after concurrent requests", balances(), {A: "1522.30", B: "24977.70", C: "50.00", FROZEN: "1000.00"})


def same_id_twice(first: online.Session, second: online.Session) -> None:
    """A06: both users submit the same request id at the same time."""
    shared = request_id(menu(first, "2"))
    menu(second, "3", shared)
    for s in (first, second):
        s.fill(B, A, "3.00", "SAME REQUEST")
    run_together(lambda: first.key("Enter()"), lambda: second.key("Enter()"))
    answers = sorted("ALREADY" if "ALREADY RECORDED BEFORE" in s.snap("same-id") else
                     "RECORDED" if "RECORDED. THE NEXT" in s.screen() else "OTHER" for s in (first, second))
    check("A06", "same id from two sessions: recorded once", answers, ["ALREADY", "RECORDED"])


def same_id_held_before_write(first: online.Session, second: online.Session) -> None:
    """A06: the debugger stops one user just before the WRITE while the other user submits the same id."""
    for s in (first, second):
        s.key("PF(3)")
    request = (B, A, "4.00", "HELD REQUEST")
    shared = request_id(menu(first, "2"))
    first.key("PF(3)")
    menu(second, "3", shared)
    second.fill(*request)
    hold_at(first, shared, request, "ABOUT TO EXECUTE")
    other = threading.Thread(target=lambda: second.key("Enter()"))
    other.start()
    other.join(3)
    check("A07", "the second user waits while the first task is held", other.is_alive(), True)
    release(first)
    other.join()
    answers = sorted("ALREADY" if "ALREADY RECORDED BEFORE" in s.snap("held-id") else
                     "RECORDED" if "RECORDED. THE NEXT" in s.screen() else "OTHER" for s in (first, second))
    check("A06", "same id while the other task is just before its WRITE: recorded once", answers, ["ALREADY", "RECORDED"])
    for _ in range(3):  # result, menu, READY: the debugger ends with KICKS
        if not first.at_ready():
            first.key("PF(3)")
            release(first)


SCENARIOS = {"main": main_scenario, "guards": guards_scenario, "concurrent": concurrent_scenario, "extract": extract_scenario,
             "refresh": refresh_scenario, "access": access_scenario, "customer": customer_scenario, "cash": cash_scenario, "history": history_scenario,
             "status": status_scenario, "demo": demo_scenario}


def run_scenarios(names: list[str], confirm: bool = False) -> int:
    for name in names:
        print(f"== {name}")
        try:
            if obank.reset(obank.BASE / "accounts.txt", confirm):
                raise RuntimeError("reset failed")
            SCENARIOS[name]()
        except Exception as e:  # the evidence file must be written whatever happens
            traceback.print_exc()
            check("-", f"{name} ran to the end", repr(e), "")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"commit": chain.git_head(), "checks": RESULTS}, indent=2) + "\n")
    passed = sum(r["ok"] for r in RESULTS)
    print(f"{passed}/{len(RESULTS)} checks pass  evidence: {OUT}")
    return jobs.OK if passed == len(RESULTS) else jobs.FAILED


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenarios", nargs="*", choices=[*SCENARIOS, []])
    ap.add_argument("--confirm", action="store_true", help="allow the test on the normal MVS (deletes HERC02.OBANK.* data)")
    a = ap.parse_args()
    if not bank.may_reset(obank.PREFIX, a.confirm):
        return jobs.USAGE
    return jobs.guarded(lambda: run_scenarios(a.scenarios or list(SCENARIOS), a.confirm))


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
