"""Recovery of the online pilot from serious failures (plan 09). Staging only; cancel and crash (TSO cancel, Hercules killed) only on copy c.

Usage: uv run scripts/staging.py --name c run ../tests/online/recovery.py [cancel] [crash_online] [crash_confirmed] [crash_batch] [crash_done] [crash_archive] [completed] [full] [control]
cancel:       the operator cancels the TSO user just before and just after the WRITE of a transfer
crash_online: Hercules is killed just after the WRITE, then MVS is started again
crash_confirmed: Hercules is killed after the teller has seen RECORDED
crash_batch:  Hercules is killed as soon as MVS has BKPOST, then the day is restarted as the RUNBOOK says
crash_done:   Hercules is killed right after the last job of a day
crash_archive: Hercules is killed during the pause of the archive job and right after its end
completed:    a completed day is examined as after a crash, then again with a lost master update (simulated)
full:         PENDING has no room for another request (genuine: a small dataset, filled)
control:      the control record of PENDING is missing (simulated damage)
"""
import os
import signal
import subprocess
import sys
import threading
import time
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import bank
import datasets
import obank
import onlinetest as t
from mflib import chain, config, console, inflight, jobs, lock
from status import hercules_pids, working_directory

A, B = t.A, t.B
DAY = "20261202"
COPY_C = Path.home() / "mainframe/staging/c"
START = {A: "1500.00", B: "25000.00", t.C: "50.00", t.FROZEN: "1000.00"}
BOTH = Decimal(START[A]) + Decimal(START[B])  # transfers between the two do not change it


def finish(number: str, amount: str, text: str) -> None:
    """What the teller does after a failure: option 3 with the same id; submit only if it is not recorded."""
    with t.session() as s:
        t.start(s)
        screen = t.menu(s, "3", number)
        if "NEVER ISSUED" in screen:  # the number itself was lost in a crash: enter it as a new transfer
            number = t.request_id(t.menu(s, "2"))
        if "NEVER ISSUED" in screen or "NOT RECORDED YET" in screen:
            s.fill(A, B, amount, text)
            s.key("Enter()")
        t.shows("F02", f"{number} is recorded in the end", s.snap(f"finish-{number}"), "RECORDED", number)


def held_transfer(amount: str, text: str, status: str) -> tuple:
    """A session that stands at `status` of the WRITE of a new transfer, with PENDING open."""
    s = t.session()
    s.__enter__()
    t.start(s)
    number = t.request_id(t.menu(s, "2"))
    s.key("PF(3)")
    t.hold_at(s, number, (A, B, amount, text), status)
    return s, number


def day_posts(day: str, expected_requests: dict, a_balance: str) -> None:
    t.check("F03", f"day {day} completes", obank.day(day, False), jobs.OK)
    t.check("F03", f"day {day}: each posted once", t.requests(), expected_requests)
    t.check("F03", f"day {day}: balances", t.balances(), START | {A: a_balance, B: str(BOTH - Decimal(a_balance))})


def cancel() -> None:
    first, one = held_transfer("10.00", "F1 CANCEL BEFORE", "ABOUT TO EXECUTE")
    cancel_user(first)
    verify()
    t.check("F01", "cancelled before the write: no record", t.requests(), {})
    finish(one, "10.00", "F1 CANCEL BEFORE")
    second, two = held_transfer("20.00", "F2 CANCEL AFTER", "COMMAND EXECUTION COMPLETE")
    cancel_user(second)
    finish(two, "20.00", "F2 CANCEL AFTER")  # the teller goes on before anyone has repaired the file
    verify()
    recorded = {one: t.row("P", A, B, "10.00"), two: t.row("P", A, B, "20.00")}
    t.check("F01", "cancelled after the write: one record each", t.requests(), recorded)
    day_posts(DAY, {one: t.row("A", A, B, "10.00", DAY), two: t.row("A", A, B, "20.00", DAY)}, "1470.00")


def verify() -> None:
    t.check("F02", "files verified after the failure", obank.run("OBVERFY"), jobs.OK)


def cancel_user(s) -> None:
    console.command("/c u=herc02", settle=5)
    s.t.close()
    users = " ".join(console.command("/d ts,l", settle=3))
    t.check("F01", "the user is gone", "HERC02" in users.split("d ts,l")[-1], False)


def crash() -> None:
    """Kill the Hercules of copy c (approved for this copy only), and start MVS again."""
    [pid] = hercules_pids()
    if working_directory(str(pid)) != COPY_C.resolve():  # hercules_pids also returns processes whose directory is unknown
        raise RuntimeError(f"process {pid} is not proven to be copy c")
    os.kill(pid, signal.SIGKILL)
    while hercules_pids():
        time.sleep(1)
    code = subprocess.run([sys.executable, str(config.REPO / "scripts/ipl.py")]).returncode
    t.check("F04", "MVS starts again after the crash", code, jobs.OK)
    time.sleep(20)  # TSO and JES2 need a moment after "initialization complete"


def crash_online() -> None:
    s, number = held_transfer("10.00", "F3 CRASH AFTER", "COMMAND EXECUTION COMPLETE")
    crash()
    s.t.close()
    verify()
    kept = t.requests()
    t.check("F04", "at most the one record", kept in ({}, {number: t.row("P", A, B, "10.00")}), True)
    print(f"  after the crash the record was {'kept' if kept else 'lost'}")
    finish(number, "10.00", "F3 CRASH AFTER")
    t.check("F04", "exactly one record", t.requests(), {number: t.row("P", A, B, "10.00")})
    day_posts(DAY, {number: t.row("A", A, B, "10.00", DAY)}, "1490.00")


HARDENED = 15  # seconds: the pause of the archive job (OBWAIT), made for cckd dhint=10 plus a margin
KEPT = 5  # seconds: a confirmed request survives a crash of Hercules (cckd dhint=1 since D-051), plus a margin


def crash_confirmed() -> None:
    """Which transfers that the teller saw as RECORDED survive a crash? Guarantee: all older than KEPT seconds."""
    s = t.session()
    s.__enter__()
    t.start(s)
    confirmed = {}
    for i in range(1, 11):
        number, screen = t.transfer(s, A, B, f"{i}.00", f"F5 CONFIRMED {i}")
        confirmed[number] = time.monotonic()
        t.shows("F05", f"{number} confirmed", screen, "RECORDED. THE NEXT", number)
        s.key("PF(3)")
        time.sleep(2)
    crashed = time.monotonic()
    crash()
    s.t.close()
    verify()
    kept = t.requests()
    for number, at in confirmed.items():
        print(f"  {number} confirmed {crashed - at:4.1f} s before the crash: {'kept' if number in kept else 'LOST'}")
    old = {number for number, at in confirmed.items() if crashed - at > KEPT}
    t.check("F05", f"{len(old)} transfers older than {KEPT} s are kept", old and old <= set(kept), True)
    lost = [i for i, number in enumerate(confirmed, 1) if number not in kept]
    t.check("F05", "no gap: only the latest are lost", lost, list(range(11 - len(lost), 11)))
    for i in lost:  # RUNBOOK: the teller asks for every number that is missing or has status I, and finishes or enters it again
        finish(list(confirmed)[i - 1], f"{i}.00", f"F5 AGAIN {i}")
    amounts = sorted(value.split()[-1] for value in t.requests().values())
    t.check("F05", "every transfer once in the end", amounts, [f"{i:09d}.00" for i in range(1, 11)])


def crash_batch() -> None:
    with t.session() as s:
        t.start(s)
        number, _ = t.transfer(s, A, B, "10.00", "F4 CRASH BATCH")
    def day_until_the_crash() -> None:
        try:
            obank.day(DAY, False)
        except jobs.JobTimeout as e:
            print(f"  the host command gave up: {e}")

    batch = threading.Thread(target=day_until_the_crash, daemon=True)
    batch.start()
    while (inflight.load() or {}).get("job") != "BKPOST":
        time.sleep(0.05)
    while not inflight.load()["number"]:
        time.sleep(0.05)
    crash()
    record = inflight.load()
    t.check("F05", "the interrupted job stays recorded, nothing else is submitted", record and record["job"], "BKPOST")
    t.check("F05", "another submission is refused", jobs.run_and_report(obank.job_jcl("OBLIST", {}), 60), jobs.TIMEOUT)
    settle(record)
    batch.join(60)
    t.check("F05", "the day continues (RUNBOOK step 4)", continue_day(), True)
    t.check("F05", "posted once", t.requests(), {number: t.row("A", A, B, "10.00", DAY)})
    t.check("F05", "balances", t.balances(), START | {A: "1490.00", B: "25010.00"})
    day_posts("20261203", {number: t.row("A", A, B, "10.00", DAY)}, "1490.00")


def continue_day() -> bool:
    """RUNBOOK step 4: restart the day, or run it if the crash lost its opening too. False: MVS says it was completed."""
    if obank.day(DAY, True) == jobs.OK:
        print("  the day was still in progress: restarted from its backup")
    elif obank.day(DAY, False) == jobs.OK:
        print("  the day had not been opened: it ran now")
    else:
        return False
    return True


def crash_done() -> None:
    """Hercules is killed right after the last job of a day: the RUNBOOK decides from MVS data what is left of it."""
    with t.session() as s:
        t.start(s)
        number, _ = t.transfer(s, A, B, "10.00", "F8 CRASH AFTER DAY")
    t.check("F08", "day complete before the crash", obank.day(DAY, False), jobs.OK)
    crash()
    verify()
    if not continue_day():
        print("  the day was completed")
        t.check("F08", "it reconciles", obank.run("BKREC", DAY), jobs.OK)
        t.check("F08", "OBDONE again ends with RC 0", jobs.run_and_report(obank.job_jcl("OBDONE", {"DATE": DAY}), 120, max_rc=0), jobs.OK)
    t.check("F08", "posted once", t.requests(), {number: t.row("A", A, B, "10.00", DAY)})
    t.check("F08", "balances", t.balances(), START | {A: "1490.00", B: "25010.00"})
    day_posts("20261203", {number: t.row("A", A, B, "10.00", DAY)}, "1490.00")


def crash_archive() -> None:
    """Hercules is killed during the pause of the archive job, then right after its end: no request is ever in neither file."""
    with t.session() as s:
        t.start(s)
        old, _ = t.transfer(s, A, B, "10.00", "F10 OLD")
    t.check("F10", "first day complete", obank.day(DAY, False), jobs.OK)
    with t.session() as s:
        t.start(s)
        recent, _ = t.transfer(s, A, B, "20.00", "F10 RECENT")
    t.check("F10", "second day complete", obank.day("20261203", False), jobs.OK)
    time.sleep(HARDENED)  # the days themselves are safe; only the archive job is at risk

    outcome: list[int] = []
    job = threading.Thread(target=archive_until_the_crash, args=(outcome,))
    job.start()
    while not (inflight.load() or {}).get("number"):
        time.sleep(0.05)
    time.sleep(6)  # the files are written in about 1 s, the pause lasts 15 s
    crash()
    job.join(60)
    if record := inflight.load():  # JES2 did not print the job
        settle(record)
    t.check("F10", "the job that was cut off is not reported as successful", outcome in ([], [jobs.FAILED]), True)
    in_one_of_the_files("during the pause", old, recent)

    t.check("F10", "archive job", obank.run("OBARCH"), jobs.OK)
    crash()
    in_one_of_the_files("right after the job", old, recent)
    t.check("F10", "archive job again", obank.run("OBARCH"), jobs.OK)
    t.check("F10", "each in its place in the end", (set(t.requests()), set(t.request_lines("OBARCL"))), ({recent}, {old}))
    with t.session() as s:
        t.start(s)
        t.shows("F10", "the old one is found by number", t.menu(s, "3", old), "THIS REQUEST IS RECORDED.", "10.00")
    t.check("F10", "balances", t.balances(), START | {A: "1470.00", B: "25030.00"})


def archive_until_the_crash(outcome: list[int]) -> None:
    try:
        outcome.append(obank.run("OBARCH"))
    except jobs.JobTimeout as e:
        print(f"  the host command gave up: {e}")


def in_one_of_the_files(when: str, old: str, recent: str) -> None:
    """RUNBOOK step 3: OBVERFY, or OBPENDR first if PENDING is not there."""
    if obank.run("OBVERFY") != jobs.OK:
        t.check("F10", "PENDING was left without its name: OBPENDR", obank.run("OBPENDR"), jobs.OK)
        verify()
    current, archived = t.requests(), t.request_lines("OBARCL")
    print(f"  crash {when}: {sorted(current)} current, {sorted(archived)} archived")
    t.check("F10", f"{when}: no request is missing", set(current) | set(archived), {old, recent})
    t.check("F10", f"{when}: the last day is current", recent in current, True)


def completed() -> None:
    """RUNBOOK step 4 for a completed day, without a crash; then with a master update that was lost (simulated)."""
    with t.session() as s:
        t.start(s)
        number, _ = t.transfer(s, A, B, "10.00", "F9 COMPLETED DAY")
    t.check("F09", "day complete", obank.day(DAY, False), jobs.OK)
    t.check("F09", "restart refused", obank.day(DAY, True) == jobs.OK, False)
    t.check("F09", "run again refused", obank.day(DAY, False) == jobs.OK, False)
    check_job("F09", "it reconciles", obank.job_jcl("BKREC", {"DATE": DAY}), True)
    history = jobs.submit_and_wait(datasets.show_jcl(f"{obank.PREFIX}HIST(0)"), 120)
    t.check("F09", "HIST(0) is of that day", DAY in Path(chain.report_path(history)).read_text(), True)
    t.check("F09", "OBDONE again ends with RC 0", jobs.run_and_report(obank.job_jcl("OBDONE", {"DATE": DAY}), 120, max_rc=0), jobs.OK)
    t.check("F09", "posted once", (t.requests(), t.balances()),
            ({number: t.row("A", A, B, "10.00", DAY)}, START | {A: "1490.00", B: "25010.00"}))
    check_job("F09", f"master record of {A} set back to its backup (simulated damage)", LOST_UPDATE, True)
    t.check("F09", "that update is gone", t.balances()[A], "1500.00")
    check_job("F09", "BKREC finds it", obank.job_jcl("BKREC", {"DATE": DAY}), False)


LOST_UPDATE = obank.card("LOSTUPD", "TEST DAMAGE") + f"""//BACK    EXEC PGM=IDCAMS
//SYSPRINT DD SYSOUT=*
//OLD      DD DSN={obank.PREFIX}ACCTBK(0),DISP=SHR
//MASTER   DD DSN={obank.PREFIX}ACCTMAST,DISP=OLD
//SYSIN    DD *
  REPRO INFILE(OLD) OUTFILE(MASTER) REPLACE COUNT(1)
/*
"""


def settle(record: dict) -> None:
    """RUNBOOK, job with unknown outcome after a restart: resolve if MVS ran it again and it finished, else discard."""
    for _ in range(12):
        if job := inflight.reconcile(record):
            print(f"  JES2 ran {record['job']} again after the start: {jobs.describe(jobs.save(job))}")
            return inflight.close(record, "RESOLVED")
        time.sleep(5)
    print(f"  no trace of {record['job']} after the start: discarded")
    inflight.close(record, "DISCARDED")


def full() -> None:
    many = (config.REPO / "tests/online/OBVOLG.cbl").read_text()
    t.check("F06", "build the generator", jobs.run_and_report(
        bank.build_jcl("OBVOLG", many, obank.copybooks(["PENDREC"]), obank.LOADLIB), 300), jobs.OK)
    fill = jobs.submit_and_wait((config.REPO / "tests/online/obfill.jcl").read_text(), 120)
    t.check("F06", "VSAM refused the next record: no space", "VSAM I/O RETURN CODE IS 28" in fill.output.read_text(), True)
    before = t.requests()
    print(f"  {len(before)} requests fill it")
    with t.session() as s:
        t.start(s)
        t.shows("F06", "no number is issued: a number needs a record", t.menu(s, "2"), "REQUESTS ARE NOT AVAILABLE NOW")
        t.shows("F06", "the same again", t.menu(s, "2"), "REQUESTS ARE NOT AVAILABLE NOW")
    t.check("F06", "no request lost or added", t.requests(), before)
    enlarge = obank.job_jcl("OBPENDX", {})
    check_job("F06", "stopped while copying", enlarge.replace("OUTDATASET(HERC02.OBANK.PENDNEW)", "OUTDATASET(HERC02.OBANK.NOSUCH)"), False)
    t.check("F06", "PENDING was not touched", t.requests(), before)
    check_job("F06", "stopped between delete and rename", enlarge.replace("ALTER HERC02.OBANK.PENDNEW", "ALTER HERC02.OBANK.NOSUCH"), False)
    check_job("F06", "OBPENDX does not start without PENDING", enlarge, False)
    check_job("F06", "OBPENDR gives the new file its name", obank.job_jcl("OBPENDR", {}), True)
    t.check("F06", "all requests still there", t.requests(), before)
    check_job("F06", "OBPENDX again, larger", obank.job_jcl("OBPENDX", {"RECORDS": "8000 4000"}), True)
    check_job("F06", "OBPENDR is refused while there is a PENDING", obank.job_jcl("OBPENDR", {}), False)
    t.check("F06", "all requests still there after that", t.requests(), before)
    with t.session() as s:
        t.start(s)
        number, screen = t.transfer(s, A, B, "10.00", "F6 FULL")
        t.shows("F06", "transfers are possible again", screen, "RECORDED. THE NEXT")
    posted = {k: f"{v.replace('P', 'A', 1)} {DAY}" for k, v in before.items()} | {number: t.row("A", A, B, "10.00", DAY)}
    day_posts(DAY, posted, str(Decimal(START[A]) + len(before) - 10))


def check_job(id_: str, what: str, jcl: str, succeeds: bool) -> None:
    t.check(id_, what, jobs.run_and_report(jcl, 120) == jobs.OK, succeeds)


def control() -> None:
    with t.session() as s:
        t.start(s)
        number, _ = t.transfer(s, A, B, "10.00", "F7 CONTROL")
    posted = {number: t.row("A", A, B, "10.00", DAY)}
    day_posts(DAY, posted, "1490.00")
    whole = obank.job_jcl("OBPENDX", {"RECORDS": "2000 1000"})
    lost = whole.replace("OUTDATASET(HERC02.OBANK.PENDNEW)", "OUTDATASET(HERC02.OBANK.PENDNEW) COUNT(1)")  # EBCDIC: the one request sorts first, the control record last
    t.check("F07", "control record removed (simulated damage)", jobs.run_and_report(lost, 120), jobs.OK)
    with t.session() as s:
        t.start(s)
        screen = t.inquiry(s, A)
        t.shows("F07", "inquiry shows nothing", screen, "NOT AVAILABLE NOW")
        t.check("F07", "no balance shown", "1,490.00" in screen, False)
        t.shows("F07", "no transfer possible", t.menu(s, "2"), "NOT AVAILABLE NOW")
    t.check("F07", "status job does not report success", obank.run("OBDONE", DAY) == jobs.OK, False)
    extract = jobs.submit_and_wait(obank.job_jcl("OBEXTR", {"DATE": "20261203"}), 120)
    t.check("F07", "no day without the control record", "OBEXTR REFUSED: NO CONTROL RECORD" in extract.output.read_text(), True)
    t.check("F07", "new control record", obank.run("OBRECTL"), jobs.OK)
    t.check("F07", "a second one is refused", obank.run("OBRECTL") == jobs.OK, False)
    with t.session() as s:
        t.start(s)
        t.check("F07", "still closed: no balance before OBDONE", "1,490.00" in t.inquiry(s, A), False)
    extract = jobs.submit_and_wait(obank.job_jcl("OBEXTR", {"DATE": "20261203"}), 120)
    t.check("F07", "no day before OBDONE", f"OBEXTR REFUSED: RUN OBDONE FOR {DAY}" in extract.output.read_text(), True)
    t.check("F07", "status job again", obank.run("OBDONE", DAY), jobs.OK)
    with t.session() as s:
        t.start(s)
        t.shows("F07", "inquiry works again", t.inquiry(s, A), "1,490.00", f"AFTER BUSINESS DAY {DAY}")
        fresh, screen = t.transfer(s, A, B, "10.00", "F7 CONTROL")
        t.shows("F07", "a new transfer that equals the old one gets a new number and is recorded", screen, "RECORDED. THE NEXT BATCH DAY POSTS IT.")
        t.check("F07", "numbering goes on after the highest number", int(fresh[2:]), int(number[2:]) + 1)
    day_posts("20261203", posted | {fresh: t.row("A", A, B, "10.00", "20261203")}, "1480.00")


SCENARIOS = {"cancel": cancel, "crash_online": crash_online, "crash_confirmed": crash_confirmed, "crash_batch": crash_batch, "crash_done": crash_done, "crash_archive": crash_archive, "completed": completed, "full": full, "control": control}


def main() -> int:
    names = sys.argv[1:] or list(SCENARIOS)
    allowed = [COPY_C] if set(names) - {"completed", "full", "control"} else [COPY_C.parent / n for n in "abc"]
    if config.MVS_HOME.resolve() not in [home.resolve() for home in allowed]:
        print("refused: cancel and crash only on staging copy c, completed, full and control only on a staging copy", file=sys.stderr)
        return jobs.USAGE
    t.SCENARIOS = SCENARIOS
    return jobs.guarded(lambda: t.run_scenarios(names))


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
