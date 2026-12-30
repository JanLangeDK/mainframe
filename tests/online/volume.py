"""Inquiry with many requests, and the archive that keeps it fast (plan 11, D-034). Staging only.

Usage: uv run scripts/staging.py --name b run ../tests/online/volume.py
Measures the account inquiry with 3,000 to 60,000 finished requests, then archives them, interrupted at every step.
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import bank
import obank
import onlinetest as t
from mflib import chain, config, jobs, lock

A, B = t.A, t.B
SIZES = (3000, 12000, 19900, 30000, 60000)
CASE = json.loads((config.REPO / "tests/online/archive.json").read_text())
MOST = CASE["inquiry_reads_at_most"]
LONGEST = 2.5  # seconds: half the time after which KICKS stops a task


def timed_inquiry(s, account: str) -> tuple[str, float]:
    """The screen and the median time of three inquiries."""
    times = []
    t.menu(s, "1")
    for _ in range(3):
        s.fill(account)
        began = time.monotonic()
        screen = s.key("Enter()")
        times.append(time.monotonic() - began)
    s.snap(f"volume-{account}")
    s.key("PF(3)")
    return screen, sorted(times)[1]


def load(count: int) -> None:
    jcl = (config.REPO / "tests/online/obvol.jcl").read_text().replace("{COUNT}", f"{count:07d}")
    t.check("H01", f"{count} finished requests in PENDING", jobs.run_and_report(jcl, 300), jobs.OK)


def measure(count: int) -> None:
    load(count)
    with t.session() as s:
        t.start(s)
        screen, seconds = timed_inquiry(s, A)
    print(f"  {count} requests: inquiry {seconds:.2f} s")
    if count > MOST:
        t.shows("H01", "too many: refused, no totals", screen, "TOO MANY REQUESTS, NO TOTALS. ASK THE OPERATOR. BALANCE AFTER 20261202")
        t.check("H01", "no request is listed", "ON0" in screen or "ON5" in screen, False)
    else:
        t.shows("H01", f"totals with {count}", screen, "PENDING IN . . . . 0.00", "PENDING OUT")
    t.check("H01", f"inquiry with {count} is below {LONGEST} s", seconds < LONGEST, True)


def archive_job(what: str, jcl: str, succeeds: bool) -> str:
    """Runs an archive job; returns its output."""
    run = jobs.submit_and_wait(jcl, 300)
    t.check("H02", what, jobs.exit_code(run) == jobs.OK, succeeds)
    return run.output.read_text()


def pause(output: str) -> int:
    """Seconds between the ends of steps COPY and WAIT, from the job log."""
    copied, waited = (time.strptime(re.search(rf"^ ?([\d.]+) JOB .* {step} .*RC=", output, re.M)[1], "%H.%M.%S") for step in ("COPY", "WAIT"))
    return int(time.mktime(waited) - time.mktime(copied)) % 86400


def records(job: str) -> dict[str, tuple[str, str]]:
    """Request id -> status and business day, of every record in PENDING (OBLIST) or the archive (OBARCL), unused numbers too."""
    lines = [line for line in t.report(job).splitlines() if line.startswith("ON")]
    return {line[:12]: (line[13], line[50:58].strip()) for line in lines}


def stays(record: tuple[str, str], last_day: str) -> bool:
    status, day = record
    age = "any" if status == "E" else "none" if status == "P" else "last completed" if day == last_day else "earlier"
    return next(r["stays"] for r in CASE["retention"] if (r["status"], r["business_day"]) == (status, age))


def archive_interrupted(last_day: str, late: str) -> None:
    """Stopped at every step: each request is always in one of the files, and what must stay is always in PENDING."""
    whole, before = obank.job_jcl("OBARCH", {}), records("OBLIST")
    archive_job("stopped before the archive is written", whole.replace("OUTFILE(PENDARC)", "OUTFILE(NOSUCH)"), False)
    t.check("H02", "nothing has changed", (records("OBLIST") == before, records("OBARCL")), (True, {}))
    old = {k: v for k, v in before.items() if not stays(v, last_day)}
    for what, there, elsewhere in (("while the new PENDING is written", "OUTDATASET(HERC02.OBANK.PENDNEW)", "OUTDATASET(HERC02.OBANK.NOSUCH)"),
                                   ("during the pause", "PGM=OBWAIT", "PGM=NOSUCH")):
        archive_job(f"stopped {what}", whole.replace(there, elsewhere), False)
        t.check("H02", "old requests are in both files", (records("OBLIST") == before, records("OBARCL") == old), (True, True))
    with t.session() as s:  # an old number, copied to the archive as unused, is used before the archive job runs again
        t.start(s)
        t.menu(s, "3", late)
        s.fill(A, B, "60.00", "H2 LATE USE")
        t.shows("H02", "a number that is in both files can be used", s.key("Enter()"), "RECORDED. THE NEXT", late)
    current = {k: v for k, v in records("OBLIST").items() if stays(v, last_day)}
    print(f"  {len(current)} records must stay: {sorted(current.values())}; {len(before) - len(current)} may leave")
    archive_job("stopped between delete and rename", whole.replace("ALTER HERC02.OBANK.PENDNEW", "ALTER HERC02.OBANK.NOSUCH"), False)
    archive_job("OBPENDR gives the new file its name", obank.job_jcl("OBPENDR", {}), True)
    t.check("H02", "what must stay is in PENDING, the rest in the archive", (records("OBLIST"), records("OBARCL") == old), (current, True))
    output = archive_job("the archive job again: nothing left to do", whole, True)
    t.check("H02", "it paused before the old file was deleted", pause(output) >= 14, True)  # clock times without fractions
    t.check("H02", "nothing has changed", (records("OBLIST"), records("OBARCL") == old), (current, True))
    archive_job("a second archive file is refused", obank.job_jcl("OBARCIN", {}), False)


def by_number(ids: dict[tuple[str, str], str]) -> None:
    """Archived requests are found by number, with the same rules for owner and supervisor."""
    with t.session() as teller, t.session(user="HERC01") as supervisor:
        for s in (teller, supervisor):
            t.start(s)
        for q in CASE["archived_request_by_number"]:
            s = supervisor if q["asked_by"] == "supervisor" else teller
            number = ids["A", "another teller" if q["asked_by"] == "another teller" else "owner"] if q["status"] == "A" else ids[q["status"], "owner"]
            t.shows("H03", f"archived {q['status']} asked for by {q['asked_by']}", t.menu(s, "3", number), *q["shows"])
            if "RECORDED" in q["shows"][0]:
                t.shows("H03", "and shown again with Enter", s.key("Enter()"), "THIS REQUEST IS RECORDED.", number)
                s.key("PF(3)")
        t.shows("H03", "a number that never existed", t.menu(teller, "3", "ON0000999999"), "NEVER ISSUED")
        screen, seconds = timed_inquiry(teller, A)
    print(f"  after the archive: inquiry {seconds:.2f} s")
    t.shows("H03", "inquiry works again", screen, "AFTER BUSINESS DAY 20261203", "PENDING OUT. . . . 100.00")
    t.check("H03", "inquiry is fast", seconds < 1, True)


def first_day() -> dict[tuple[str, str], str]:
    """A posted, a rejected and two unused numbers of the teller, a posted request of the supervisor."""
    ids = {}
    with t.session() as teller, t.session(user="HERC01") as supervisor:
        t.start(teller)
        t.start(supervisor)
        ids["A", "owner"], _ = t.transfer(teller, A, B, "10.00", "H1 TELLER")
        teller.key("PF(3)")
        ids["R", "owner"], _ = t.transfer(teller, t.C, B, "9000.00", "H1 REJECTED")
        teller.key("PF(3)")
        ids["I", "owner"] = t.request_id(t.menu(teller, "2"))
        teller.key("PF(3)")
        ids["I", "used late"] = t.request_id(t.menu(teller, "2"))
        ids["A", "another teller"], _ = t.transfer(supervisor, A, B, "20.00", "H1 SUPERVISOR")
    t.check("H01", "first day completes", obank.day("20261202", False), jobs.OK)
    return ids


def second_day() -> None:
    """The archive job is refused while the day is in progress and while its results are not published."""
    with t.session() as s:
        t.start(s)
        t.transfer(s, A, B, "30.00", "H2 LAST DAY")
    for job in ("OBEXTR", "BKVAL", "BKBKUP"):
        t.check("H02", f"second day: {job}", obank.run(job, "20261203"), jobs.OK)
    t.check("H02", "refused while a day is in progress", "A DAY IS IN PROGRESS" in archive_job("ends in error", obank.job_jcl("OBARCH", {}), False), True)
    t.check("H02", "the batch completes the day", chain.run_day("20261203", "", True, obank.job_jcl)[0], jobs.OK)
    t.check("H02", "refused before OBDONE", "RUN OBDONE FOR 20261203" in archive_job("ends in error", obank.job_jcl("OBARCH", {}), False), True)
    t.check("H02", "OBDONE", obank.run("OBDONE", "20261203"), jobs.OK)


def third_day(waiting: str, unused: str, late: str) -> None:
    """What stayed in PENDING is still usable: the fresh number, and a request the batch has already taken."""
    with t.session() as s:
        t.start(s)
        t.shows("H03", "the fresh number can still be used", t.menu(s, "3", unused), "NOT RECORDED YET")
        s.fill(A, B, "50.00", "H3 FRESH NUMBER")
        t.shows("H03", "and is recorded", s.key("Enter()"), "RECORDED. THE NEXT", unused)
    t.check("H03", "extract takes all three", obank.run("OBEXTR", "20261204"), jobs.OK)
    t.check("H03", "archive with requests IN BATCH", obank.run("OBARCH"), jobs.OK)
    t.check("H03", "they stay", sorted(k for k, v in records("OBLIST").items() if v[0] == "E"), sorted([waiting, unused, late]))
    t.check("H03", "third day posts them", obank.day("20261204", False), jobs.OK)
    t.check("H03", "balances", t.balances(), {A: "1290.00", B: "25210.00", t.C: "50.00", t.FROZEN: "1000.00"})


def next_archive(archived: int, posted: set[str], late: str) -> None:
    """Without interruption. Then the archive gets a larger file, interrupted as well."""
    t.check("H04", "third day is current", set(records("OBLIST")) >= posted, True)
    t.check("H04", "archive job", obank.run("OBARCH"), jobs.OK)
    t.check("H04", "the request of the day before left", (set(records("OBLIST")), len(records("OBARCL"))), (posted, archived + 1))
    larger = obank.job_jcl("OBARCX", {})
    archive_job("larger archive stopped between delete and rename", larger.replace("ALTER HERC02.OBANK.ARCNEW", "ALTER HERC02.OBANK.NOSUCH"), False)
    archive_job("OBARCR gives it its name", obank.job_jcl("OBARCR", {}), True)
    archive_job("larger archive", larger, True)
    t.check("H04", "fourth day completes", obank.day("20261205", False), jobs.OK)
    t.check("H04", "archive job", obank.run("OBARCH"), jobs.OK)
    final = records("OBARCL")
    t.check("H04", "nothing is current; the archive is complete", (records("OBLIST"), len(final)), ({}, archived + 1 + len(posted) - 1))
    t.check("H04", "the number used late is archived as posted, not as unused", final[late], ("A", "20261204"))


def control_record_lost(last_archived: int) -> None:
    """The highest number is only in the archive: new numbers must go on after it."""
    with t.session() as s:
        t.start(s)
        t.request_id(t.menu(s, "2"))  # PENDING needs one record besides the control record
    lost = obank.job_jcl("OBPENDX", {}).replace("OUTDATASET(HERC02.OBANK.PENDNEW)", "OUTDATASET(HERC02.OBANK.PENDNEW) COUNT(1)")
    archive_job("control record removed (simulated damage)", lost, True)
    archive_job("the archive job is refused", obank.job_jcl("OBARCH", {}), False)
    t.check("H05", "OBRECTL", obank.run("OBRECTL"), jobs.OK)
    t.check("H05", "OBDONE", obank.run("OBDONE", "20261205"), jobs.OK)
    with t.session() as s:
        t.start(s)
        number, screen = t.transfer(s, A, B, "1.00", "H5 AFTER REPAIR")
    t.shows("H05", "a new transfer is recorded", screen, "RECORDED. THE NEXT")
    t.check("H05", "its number follows the highest archived one", int(number[2:]), last_archived + 1)


def volume() -> None:
    many = (config.REPO / "tests/online/OBVOLG.cbl").read_text()
    t.check("H01", "build the generator", jobs.run_and_report(
        bank.build_jcl("OBVOLG", many, obank.copybooks(["PENDREC"]), obank.LOADLIB), 300), jobs.OK)
    ids = first_day()
    t.check("H01", "room for many requests", obank.run("OBPENDX", RECORDS="70000 5000"), jobs.OK)
    for count in SIZES:
        measure(count)
    second_day()
    with t.session() as s:
        t.start(s)
        waiting, _ = t.transfer(s, A, B, "40.00", "H2 WAITING")
        s.key("PF(3)")
        unused = t.request_id(t.menu(s, "2"))
    late = ids["I", "used late"]
    archive_interrupted("20261203", late)
    by_number(ids)
    third_day(waiting, unused, late)
    next_archive(SIZES[-1] + len(ids), {waiting, unused, late}, late)
    control_record_lost(5000000000 + SIZES[-1])


def main() -> int:
    if "staging" not in config.MVS_HOME.resolve().parts:
        print("refused: only on a staging copy", file=sys.stderr)
        return jobs.USAGE
    t.SCENARIOS = {"volume": volume}
    return jobs.guarded(lambda: t.run_scenarios(["volume"]))


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
