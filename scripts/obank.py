"""Online banking pilot on KICKS (docs/online/): build it, set up its data, run its batch day.

Usage: uv run scripts/obank.py setup                  allocate HERC02.OBANK.LOADLIB and .CLIST (once)
       uv run scripts/obank.py build [NAME ...]       batch and online programs, maps, tables, clist (default: all, in
                                                      order; NAME: a program, a map set, COPYBOOKS, TABLES or CLIST)
       uv run scripts/obank.py reset [--confirm] [--accounts FILE]  (--confirm: required on the normal MVS) fresh test data (HERC02.OBANK.* only): BKINIT, BKLOADM, OBINIT
       uv run scripts/obank.py day YYYYMMDD [--restart]  OBEXTR, the unchanged daily batch chain, OBDONE
                                                      (--restart: after a failure later than BKBKUP's refusal)
       uv run scripts/obank.py run JOB [--date D] [--records "P S"]  one job (OBDONE, OBLIST, BKDUMP, ...;
                                                      records: size for OBPENDX, OBARCX and OBRPTX, primary and secondary)
The batch programs are the existing ones (HERC02.BANK.LOADLIB, read only); their JCL is pointed at HERC02.OBANK.*.
Exit:  as all scripts (0 ok, 1 RC>4, 2 failure, 3 timeout, 4 unreachable, 5 usage)
"""
import argparse
import re
import sys
import time
from pathlib import Path

import bank
import kicks
from mflib import chain, cobol, config, jobs, lock

ONLINE = config.REPO / "banking" / "online"
PREFIX = "HERC02.OBANK."
LOADLIB, CLIST = PREFIX + "LOADLIB", PREFIX + "CLIST"
KIK, KIKSYS = f"{kicks.HLQ}.KICKS.V1R5M0", f"{kicks.HLQ}.KICKSSYS.V1R5M0"
PROCLIB = f"{KIKSYS}.PROCLIB"
BASE = config.REPO / "tests" / "banking" / "base"
ASM = ["OBWAIT"]
BATCH = ["OBSEED", "OBEXTR", "OBSTAT", "OBLIST", "OBDAYCK", "OBVIEW", "OBRECT", "OBACCS", "OBARCH", "OBTYPE", "OBPUB"]
MAPS = ["OBSMENU", "OBSINQ", "OBSXFR", "OBSRES", "OBSCUS", "OBSCSH", "OBSHIS", "OBSOPS"]
PROGRAMS = ["OBMENU", "OBINQ", "OBXFR", "OBAUTH", "OBCUS", "OBHIS", "OBOPS"]
TRANSACTIONS = {"OBMN": "OBMENU", "OBIN": "OBINQ", "OBXF": "OBXFR", "OBCU": "OBCUS", "OBHI": "OBHIS", "OBOP": "OBOPS"}
KEPT_REPORTS = {"BKSTM": "STMT", "BKEXC": "EXCEPT", "BKREC": "RECON"}  # batch reports that OBPUB also needs, and their dataset WORK.x
RECORDS = {"OBARCX": "60000 30000", "OBRPTX": "60000 30000"}  # others "4000 2000", twice the size OBINIT gives PENDING
FILES = ["ACCTONL", "PENDING", "ACCESS", "PENDARC", "CUSTONL", "REPORTS"]
ACCESS = ONLINE / "access.txt"  # who may do what, loaded by OBACCES
INSTREAM_TRANIN = "//TRANIN   DD DATA,DLM=@@\n@@\n"


def card(name: str, text: str) -> str:
    return bank.CARD.format(name=name, text=text) + "\n"


def instream(text: str) -> str:
    return "DD DATA,DLM=@@\n" + text.rstrip("\n") + "\n@@\n"


def copybooks(names: list[str]) -> dict[str, str]:
    """The named copybooks, from the online directory first, then the batch one."""
    members = {}
    for name in names:
        online = ONLINE / "copybooks" / f"{name}.cpy"
        members[name] = (online if online.exists() else chain.BANK / "copybooks" / f"{name}.cpy").read_text()
    return members


def setup_jcl() -> str:
    return card("OBSETUP", "ONLINE SETUP") + f"""//ALLOC   EXEC PGM=IEFBR14
//L        DD DSN={LOADLIB},DISP=(NEW,CATLG),UNIT=SYSDA,
//            VOL=SER=TSO002,SPACE=(TRK,(30,10,20)),
//            DCB=(RECFM=U,BLKSIZE=6144)
//C        DD DSN={CLIST},DISP=(NEW,CATLG),UNIT=SYSDA,
//            VOL=SER=TSO002,SPACE=(TRK,(5,5,5)),
//            DCB=(RECFM=FB,LRECL=80,BLKSIZE=3120)
"""


def update_jcl(name: str, library: str, members: dict[str, str]) -> str:
    """IEBUPDTE job that adds or replaces members of a source library."""
    return (card(name, "OBANK SRC") + "//UPD     EXEC PGM=IEBUPDTE,PARM=NEW\n//SYSPRINT DD SYSOUT=*\n"
            f"//SYSUT2   DD DSN={library},DISP=OLD\n" + "\n".join(cobol.update_sysin(members)) + "\n")


def map_jcl(name: str) -> str:
    source = (ONLINE / "bms" / f"{name}.bms").read_text()
    return (card(name, "MAP") + f"//JOBPROC  DD DSN={PROCLIB},DISP=SHR\n//MAP     EXEC KIKMAPS,MAPNAME={name}\n"
            "//COPY.SYSUT1 " + instream(source))


def program_jcl(name: str) -> str:
    source = (ONLINE / "cobol" / f"{name}.cbl").read_text()
    return (card(name, "OBANK PGM") + f"//JOBPROC  DD DSN={PROCLIB},DISP=SHR\n//PGM     EXEC K2KCOBCL\n"
            "//COPY.SYSUT1 " + instream(source) +
            "//LKED.SYSIN " + instream(f" INCLUDE SKIKLOAD(KIKCOBGL)\n ENTRY {name}\n NAME {name}(R)"))


def asm_jcl(name: str) -> str:
    source = (ONLINE / "asm" / f"{name}.asm").read_text()
    return (card(name, "OBANK ASM") + "//ASM     EXEC PGM=IFOX00,PARM='OBJECT,NODECK'\n//SYSPRINT DD SYSOUT=*\n"
            "//SYSLIB   DD DSN=SYS1.MACLIB,DISP=SHR\n" +
            "".join(f"//SYSUT{i}   DD UNIT=SYSDA,SPACE=(TRK,(20,10))\n" for i in (1, 2, 3)) +
            "//SYSGO    DD DSN=&&OBJ,DISP=(NEW,PASS),UNIT=SYSDA,SPACE=(TRK,(5,5)),\n//            DCB=(RECFM=FB,LRECL=80,BLKSIZE=800)\n"
            "//SYSIN    " + instream(source) +
            "//LKED    EXEC PGM=IEWL,COND=(0,NE)\n//SYSPRINT DD SYSOUT=*\n//SYSUT1   DD UNIT=SYSDA,SPACE=(TRK,(10,5))\n"
            f"//SYSLMOD  DD DSN={LOADLIB}({name}),DISP=SHR\n//SYSLIN   DD DSN=&&OBJ,DISP=(OLD,DELETE)\n")


def table_jcl(kind: str, changes: list[str]) -> str:
    """The shipped sample table job with `changes`, stored as suffix OB (the shipped tables stay unchanged)."""
    return kicks.shipped_jcl(f"{KIKSYS}.INSTLIB(KIK{kind}1$)", f"KIK{kind}OB", [
        "SUFFIX=1$=>SUFFIX=OB", *changes, f"{KIKSYS}.SKIKLOAD(KIK{kind}1$)=>{KIK}.SKIKLOAD(KIK{kind}OB)"])


def added(kind: str, entries: list[str]) -> list[str]:
    """The change that adds `entries` at the end of a table."""
    final = f"         KIK{kind} TYPE=FINAL"
    return [f"{final}=>" + "\n".join([*(f"         KIK{kind} {e}" for e in entries), final])]


def tables() -> list[str]:
    """Transactions, programs and maps, files, the batch control record as a queue, and the start table that names them and the first transaction."""
    first = "PLTPI=OBMN,".rjust(26).ljust(71) + "*\n"
    return [
        table_jcl("PCT", added("PCT", [f"TYPE=ENTRY,TRANSID={t},PROGRAM={p}" for t, p in TRANSACTIONS.items()])),
        table_jcl("PPT", added("PPT", [f"TYPE=ENTRY,PROGRAM={p},PGMLANG=CMDLVL" for p in PROGRAMS]
                               + [f"TYPE=ENTRY,PROGRAM={m},USAGE=MAP" for m in MAPS])),
        table_jcl("FCT", added("FCT", [f"TYPE=DATASET,DATASET={f}" for f in FILES])),
        table_jcl("DCT", added("DCT", ["TYPE=EXTRA,DESTID=OBSC,FILE=SYSCTL,OPEN=DEFERRED"])),
        table_jcl("SIT", ["DCT=1$=>DCT=OB", "PPT=1$=>PPT=OB", "PCT=1$=>PCT=OB", "FCT=1$=>FCT=OB",
                          "               TSP=1$=>" + first + "               TSP=1$"])]


def decks(target: str) -> list[str]:
    """The job decks that build one target."""
    if target in BATCH:
        source = (ONLINE / "cobol" / f"{target}.cbl").read_text()
        return [bank.build_jcl(target, source, copybooks(cobol.copy_members(source)), LOADLIB)]
    if target in ASM:
        return [asm_jcl(target)]
    if target in MAPS:
        return [map_jcl(target)]
    if target in PROGRAMS:
        return [program_jcl(target)]
    if target == "COPYBOOKS":
        return [update_jcl("OBCOPY", f"{KIK}.COBCOPY", copybooks(["PENDREC", "OBCOMM", "ACCTREC", "ACCSREC", "AUTHCOM", "CUSTREC", "RPTREC", "SYSCTL"]))]
    if target == "TABLES":
        return tables()
    if target == "CLIST":
        return [update_jcl("OBCLIST", CLIST, {"OBANK": (ONLINE / "clist" / "OBANK.clist").read_text()})]
    raise ValueError(f"unknown build target {target}")


def build(names: list[str]) -> int:
    for name in names or [*BATCH, *ASM, "COPYBOOKS", *MAPS, *PROGRAMS, "TABLES", "CLIST"]:
        for jcl in decks(name.upper()):
            code = jobs.run_and_report(jcl, 300)
            if code:
                return code
    return jobs.OK


def day_check(date: str) -> str:
    """Extra step of BKBKUP: only a day whose validated input is exactly its extract may be opened."""
    return f"""//DAYCHECK EXEC PGM=OBDAYCK,COND=(0,NE)
//STEPLIB  DD DSN={LOADLIB},DISP=SHR
//SYSOUT   DD SYSOUT=*
//BKDATE   DD *
{date}
/*
//VALCTL   DD DSN={PREFIX}WORK.VALCTL,DISP=SHR
//VALID    DD DSN={PREFIX}WORK.VALID,DISP=SHR
//VALREJ   DD DSN={PREFIX}WORK.VALREJ,DISP=SHR
//PENDING  DD DSN={PREFIX}PENDING,DISP=OLD
"""


def keep_report(job: str, jcl: str) -> str:
    """The batch report goes to a dataset first and is then printed from it, unchanged; not when its step did not run."""
    dataset = f"{PREFIX}WORK.{KEPT_REPORTS[job]}"
    report = re.search(r"//REPORT   DD (SYSOUT=Z.*)\n", jcl)
    before = re.findall(r"^//(\w+) +EXEC", jcl[:report.start()], re.M)[:-1]
    condition = ",\n//             ".join(f"(0,NE,{step})" for step in before)
    step = (f"//PRINT   EXEC PGM=IEBGENER,\n//             COND=({condition})\n//SYSPRINT DD SYSOUT=*\n//SYSIN    DD DUMMY\n"
            f"//SYSUT1   DD DSN={dataset},DISP=SHR\n//SYSUT2   DD {report[1]}\n")
    jcl = jcl.replace(report[0], f"//REPORT   DD DSN={dataset},DISP=OLD\n")
    return jcl.replace("//DONE ", step + "//DONE ")


def job_jcl(job: str, values: dict[str, str]) -> str:
    """An online job, or a batch job pointed at the pilot's datasets with TRANIN from the extract."""
    path = ONLINE / "jcl" / f"{job}.jcl"
    if path.exists():
        text = path.read_text()
        for name, default in (("DATE", ""), ("RECORDS", RECORDS.get(job, "4000 2000")), ("ACCESS", ACCESS.read_text().rstrip("\n"))):
            text = text.replace(f"{{{name}}}", values.get(name, default))
        return text
    text = chain.job_jcl(job, {"TRANSACTIONS": ""} | values)
    text = re.sub(rf"{re.escape(bank.PREFIX)}(?!LOADLIB)", PREFIX, text)
    if job == "BKBKUP":
        text = text.replace("//BACKUP  EXEC", day_check(values["DATE"]) + "//BACKUP  EXEC")
    if job in KEPT_REPORTS:
        text = keep_report(job, text)
    return text.replace(INSTREAM_TRANIN, f"//TRANIN   DD DSN={PREFIX}TRANIN,DISP=SHR\n")


def run(job: str, day: str = "", **values: str) -> int:
    return jobs.run_and_report(job_jcl(job, {"DATE": day} | values), 600)


def reset(accounts: Path, confirm: bool = False, customers: Path = BASE / "customers.txt") -> int:
    code = bank.reset(PREFIX, (LOADLIB, CLIST), confirm)
    masters = {"ACCOUNTS": accounts.read_text().rstrip("\n"),
               "CUSTOMERS": customers.read_text().rstrip("\n")}
    return code or run("BKINIT") or run("BKLOADM", **masters) or run("OBINIT") or run("OBARCIN") or run("OBCUSIN") or run("OBRPTIN") or run("OBACCES")


def run_command(job: str, date: str, records: str, confirm: bool) -> int:
    jcl = job_jcl(job, {"DATE": date} | ({"RECORDS": records} if records else {}))
    return jobs.run_and_report(jcl, 600) if bank.may_run(jcl, PREFIX, confirm) else jobs.USAGE


def valid_date(date: str) -> bool:
    try:
        return time.strftime("%Y%m%d", time.strptime(date, "%Y%m%d")) == date
    except ValueError:
        return False


def day(date: str, restart: bool) -> int:
    """OBEXTR (not on a restart: the day's input is fixed), the daily chain, OBDONE. Stops at the first failure."""
    if not valid_date(date):
        print(f"error: {date} is not a date (YYYYMMDD)", file=sys.stderr)
        return jobs.USAGE
    code = jobs.OK if restart else run("OBEXTR", date)
    return code or chain.run_day(date, "", restart, job_jcl)[0] or run("OBDONE", date)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["setup", "build", "reset", "day", "run"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--accounts", type=Path, default=BASE / "accounts.txt")
    ap.add_argument("--date", default="")
    ap.add_argument("--records", default="")
    ap.add_argument("--restart", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if a.action in ("day", "run") and len(a.names) != 1:
        ap.error(f"{a.action} takes one argument")
    actions = {"setup": lambda: jobs.run_and_report(setup_jcl(), 120), "build": lambda: build(a.names),
               "reset": lambda: reset(a.accounts, a.confirm), "day": lambda: day(a.names[0], a.restart),
               "run": lambda: run_command(a.names[0].upper(), a.date, a.records, a.confirm)}
    return jobs.guarded(actions[a.action])


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
