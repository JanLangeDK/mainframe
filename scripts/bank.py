"""Banking application on MVS: set up libraries, build programs, run batch jobs.

Usage: uv run scripts/bank.py setup                   allocate HERC02.BANK.LOADLIB (once)
       uv run scripts/bank.py reset [--confirm]       delete all HERC02.BANK.* test data except LOADLIB
                                                      (--confirm: required on the normal MVS)
       uv run scripts/bank.py build NAME [NAME ...]   compile + link banking/cobol/NAME.cbl into the load library
       uv run scripts/bank.py compress                give the space of replaced programs in the load library back (after SE37 in a
                                                      build; waits while the library is in use; if it is interrupted, build again)
       uv run scripts/bank.py day YYYYMMDD [--transactions FILE] [--restart]
                                                      run the daily chain (--restart: restore masters, resume
                                                      at BKPOST; evidence in results/bank/)
       uv run scripts/bank.py run JOB [--date YYYYMMDD] [--set K=V ...] [--file K=PATH ...]
                                                      submit banking/jcl/JOB.jcl with {DATE}, {K} substituted
                                                      (--file: the file's lines, e.g. instream test data)
Exit:  as all scripts (0 ok, 1 RC>4, 2 failure, 3 timeout, 4 unreachable, 5 usage)
"""
import argparse
import os
import sys
from pathlib import Path

import datasets
from mflib import chain, cobol, config, jobs, lock

BANK = chain.BANK
PREFIX = "HERC02.BANK."
LOADLIB = PREFIX + "LOADLIB"
LOADS_START_DATA = "TEST ENVIRONMENT ONLY"  # comment in the JCL of BKLOADM, BKFIXV and OBINIT; may_run depends on it
CARD = "//{name:<8} JOB (BANK),'{text}',CLASS=A,MSGCLASS=A,MSGLEVEL=(1,1),\n//             USER=HERC02"


def setup_jcl() -> str:
    return "\n".join([CARD.format(name="BKSETUP", text="BANK SETUP"), "//ALLOC   EXEC PGM=IEFBR14",
                      f"//LIB      DD DSN={LOADLIB},DISP=(NEW,CATLG),UNIT=SYSDA,",
                      "//            SPACE=(TRK,(30,10,20)),DCB=(RECFM=U,BLKSIZE=6144)"]) + "\n"


def compress_jcl(loadlib: str = LOADLIB) -> str:
    """IEBCOPY of the library onto itself. Every build leaves the old copy of the program behind as dead space."""
    return "\n".join([CARD.format(name="BKCOMPR", text="COMPRESS"), "//COPY    EXEC PGM=IEBCOPY", "//SYSPRINT DD SYSOUT=*", f"//LIB      DD DSN={loadlib},DISP=OLD",
                      "//SYSUT3   DD UNIT=SYSDA,SPACE=(TRK,(5,5))", "//SYSUT4   DD UNIT=SYSDA,SPACE=(TRK,(5,5))",
                      "//SYSIN    DD *", "  COPY OUTDD=LIB,INDD=LIB", "/*"]) + "\n"


def reset_jcl(entries: list[tuple[str, str]], prefix: str = PREFIX, keep: tuple[str, ...] = (LOADLIB,)) -> str:
    """Scratch catalogued non-VSAM data (GDG generations included), then clusters and GDG bases, then the GDG
    model DSCBs on TSO001. `keep` is kept (default LOADLIB); names outside `prefix` are never touched."""
    entries = [(kind, dsn) for kind, dsn in entries if dsn.startswith(prefix)]
    nonvsam = [dsn for kind, dsn in entries if kind == "NONVSAM" and dsn not in keep]
    clusters = [dsn for kind, dsn in entries if kind == "CLUSTER"]
    gdgs = [dsn for kind, dsn in entries if kind == "GDG BASE"]
    cards = [CARD.format(name="BKRESET", text="RESET")]
    if nonvsam:
        cards.append("//SCRATCH EXEC PGM=IEFBR14")
        cards += [f"//D{i:<7}DD DSN={dsn},DISP=(OLD,DELETE)" for i, dsn in enumerate(nonvsam)]
    cards += ["//UNCAT   EXEC PGM=IDCAMS", "//SYSPRINT DD SYSOUT=*", "//SYSIN    DD *",
              *[f"  DELETE {dsn} CLUSTER PURGE" for dsn in clusters], *[f"  DELETE {dsn} GDG" for dsn in gdgs],
              "  SET MAXCC=0", "/*"]
    if gdgs:
        cards.append("//MODELS  EXEC PGM=IEFBR14")
        for i, dsn in enumerate(gdgs):
            cards += [f"//M{i:<7}DD DSN={dsn},DISP=(MOD,DELETE),UNIT=SYSDA,", "//            VOL=SER=TSO001,SPACE=(TRK,0)"]
    return "\n".join(cards) + "\n"


def may_reset(prefix: str, confirm: bool) -> bool:
    """Data may be deleted on a staging copy or when the operator confirms; an evaluation experiment may delete the batch
    test data (HERC02.BANK.*), never the online demonstration data."""
    if confirm or not config.IS_NORMAL or (os.environ.get("MF_EXPERIMENT") and prefix == PREFIX):
        return True
    print(f"refused: this deletes every {prefix}* dataset on the normal MVS (accounts, history, pending requests), "
          "keeping only programs.\nTests belong on a staging copy (scripts/staging.py run ...). To do it here, add --confirm. "
          "Nothing was changed.", file=sys.stderr)
    return False


def may_run(jcl: str, prefix: str, confirm: bool) -> bool:
    """Jobs that load start data over the existing data say so in their JCL; they need the same permission as a reset."""
    return LOADS_START_DATA not in jcl or may_reset(prefix, confirm)


def reset(prefix: str = PREFIX, keep: tuple[str, ...] = (LOADLIB,), confirm: bool = False) -> int:
    if not may_reset(prefix, confirm):
        return jobs.USAGE
    run = jobs.submit_and_wait(datasets.listcat_jcl(prefix.rstrip(".")), 120)
    if jobs.exit_code(run):
        print(jobs.describe(run), file=sys.stderr)
        return jobs.exit_code(run)
    return jobs.run_and_report(reset_jcl(datasets.ENTRY.findall(run.job.text), prefix, keep), 300)


def build_jcl(name: str, source: str, copybooks: dict[str, str], loadlib: str = LOADLIB) -> str:
    """Compile with a temporary copybook PDS; link into loadlib(name); autocall finds subprograms in loadlib."""
    cards = [CARD.format(name=f"BB{name[2:8]}", text=name)]
    if copybooks:
        cards += cobol.copylib_step(copybooks)
    cards += [f"//COB     EXEC PGM=IKFCBL00,PARM='LOAD,LIB,SUPMAP,{cobol.COB_PARM}'",
              "//SYSPRINT DD SYSOUT=*",
              *[f"//SYSUT{i}   DD UNIT=SYSDA,SPACE=(460,(700,100))" for i in range(1, 5)],
              "//SYSLIN   DD DSN=&&OBJ,DISP=(NEW,PASS),UNIT=SYSDA,SPACE=(80,(500,100))"]
    if copybooks:
        cards += ["//SYSLIB   DD DSN=&&COPYLIB,DISP=(OLD,DELETE)"]
    cards += ["//SYSIN    DD DATA,DLM=@@", *source.rstrip("\n").splitlines(), "@@",
              "//LKED    EXEC PGM=IEWL,PARM='LIST,XREF,LET',COND=(4,LT)",
              "//SYSLIN   DD DSN=&&OBJ,DISP=(OLD,DELETE)",
              "//SYSLIB   DD DSN=SYS1.COBLIB,DISP=SHR",
              f"//         DD DSN={loadlib},DISP=SHR",
              f"//SYSLMOD  DD DSN={loadlib}({name}),DISP=SHR",
              "//SYSUT1   DD UNIT=SYSDA,SPACE=(1024,(50,20))",
              "//SYSPRINT DD SYSOUT=*"]
    return "\n".join(cards) + "\n"


def day(a) -> int:
    if len(a.names) != 1 or not a.names[0].isdigit() or len(a.names[0]) != 8:
        print("day takes one business date YYYYMMDD", file=sys.stderr)
        return jobs.USAGE
    def run() -> int:
        transactions = Path(a.transactions).read_text().rstrip("\n") if a.transactions else ""
        return chain.run_day(a.names[0], transactions, a.restart)[0]
    return jobs.guarded(run)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["setup", "reset", "build", "compress", "day", "run"])
    ap.add_argument("names", nargs="*", type=config.sandbox_path)
    ap.add_argument("--date")
    ap.add_argument("--set", action="append", default=[], metavar="K=V")
    ap.add_argument("--file", action="append", default=[], metavar="K=PATH", type=config.sandbox_path)
    ap.add_argument("--transactions", metavar="FILE", type=config.sandbox_path)
    ap.add_argument("--restart", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    if a.action == "setup":
        return jobs.run_and_report(setup_jcl(), 120)
    if a.action == "compress":
        return jobs.run_and_report(compress_jcl(), 300)
    if a.action == "reset":
        return jobs.guarded(lambda: reset(confirm=a.confirm))
    if a.action == "build":
        worst = 0
        for name in map(str.upper, a.names):
            source = (BANK / "cobol" / f"{name}.cbl").read_text()
            jcl = build_jcl(name, source, cobol.load_copybooks(source, BANK / "copybooks"))
            worst = max(worst, jobs.run_and_report(jcl, 300))
        return worst
    if a.action == "day":
        return day(a)
    if len(a.names) != 1:
        print("run takes one job name", file=sys.stderr)
        return jobs.USAGE
    values = dict(kv.split("=", 1) for kv in a.set) | ({"DATE": a.date} if a.date else {})
    try:
        values |= {k: Path(path).read_text().rstrip("\n") for k, path in (kv.split("=", 1) for kv in a.file)}
        jcl = chain.job_jcl(a.names[0].upper(), values)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    if not may_run(jcl, PREFIX, a.confirm):
        return jobs.USAGE
    return jobs.run_and_report(jcl, 600)


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
