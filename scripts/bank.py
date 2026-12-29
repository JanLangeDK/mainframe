"""Banking application on MVS: set up libraries, build programs, run batch jobs.

Usage: uv run scripts/bank.py setup                   allocate HERC02.BANK.LOADLIB (once)
       uv run scripts/bank.py build NAME [NAME ...]   compile + link banking/cobol/NAME.cbl into the load library
       uv run scripts/bank.py run JOB [--date YYYYMMDD] [--set K=V ...] [--file K=PATH ...]
                                                      submit banking/jcl/JOB.jcl with {DATE}, {K} substituted
                                                      (--file: the file's lines, e.g. instream test data)
Exit:  as all scripts (0 ok, 1 RC>4, 2 failure, 3 timeout, 4 unreachable, 5 usage)
"""
import argparse
import sys
from pathlib import Path

from mflib import cobol, config, jobs

BANK = config.REPO / "banking"
LOADLIB = "HERC02.BANK.LOADLIB"
CARD = "//{name:<8} JOB (BANK),'{text}',CLASS=A,MSGCLASS=A,MSGLEVEL=(1,1),\n//             USER=HERC02"


def setup_jcl() -> str:
    return "\n".join([CARD.format(name="BKSETUP", text="BANK SETUP"), "//ALLOC   EXEC PGM=IEFBR14",
                      f"//LIB      DD DSN={LOADLIB},DISP=(NEW,CATLG),UNIT=SYSDA,",
                      "//            SPACE=(TRK,(30,10,20)),DCB=(RECFM=U,BLKSIZE=6144)"]) + "\n"


def build_jcl(name: str) -> str:
    """Compile with a temporary copybook PDS; link into LOADLIB(name); autocall finds subprograms in LOADLIB."""
    source = (BANK / "cobol" / f"{name}.cbl").read_text()
    copybooks = cobol.load_copybooks(source, BANK / "copybooks")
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
              f"//         DD DSN={LOADLIB},DISP=SHR",
              f"//SYSLMOD  DD DSN={LOADLIB}({name}),DISP=SHR",
              "//SYSUT1   DD UNIT=SYSDA,SPACE=(1024,(50,20))",
              "//SYSPRINT DD SYSOUT=*"]
    return "\n".join(cards) + "\n"


def job_jcl(job: str, values: dict[str, str]) -> str:
    text = (BANK / "jcl" / f"{job}.jcl").read_text()
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    if "{" in text.replace("{{", ""):
        raise ValueError(f"unsubstituted placeholder in {job}.jcl")
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["setup", "build", "run"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--date")
    ap.add_argument("--set", action="append", default=[], metavar="K=V")
    ap.add_argument("--file", action="append", default=[], metavar="K=PATH")
    a = ap.parse_args()
    if a.action == "setup":
        return jobs.run_and_report(setup_jcl(), 120)
    if a.action == "build":
        worst = 0
        for name in a.names:
            worst = max(worst, jobs.run_and_report(build_jcl(name.upper()), 300))
        return worst
    if len(a.names) != 1:
        print("run takes one job name", file=sys.stderr)
        return jobs.USAGE
    values = dict(kv.split("=", 1) for kv in a.set) | ({"DATE": a.date} if a.date else {})
    try:
        values |= {k: Path(path).read_text().rstrip("\n") for k, path in (kv.split("=", 1) for kv in a.file)}
        jcl = job_jcl(a.names[0].upper(), values)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    return jobs.run_and_report(jcl, 600)


if __name__ == "__main__":
    sys.exit(main())
