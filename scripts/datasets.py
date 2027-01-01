"""Read-only dataset inspection via batch jobs (no TSO needed).

Usage: uv run scripts/datasets.py list LEVEL         e.g. list SYS2      (IDCAMS LISTCAT LEVEL)
       uv run scripts/datasets.py show 'DSN(MEMBER)'  e.g. show 'SYS2.PROCLIB(COBUCLG)' (IEBGENER to SYSOUT)
Exit:  as submit.py
"""
import argparse
import re
import sys

from mflib import jobs, lock

HEAD = "//{name} JOB (LAB),'DATASETS',CLASS=A,MSGCLASS=A,MSGLEVEL=(1,1)"
ENTRY = re.compile(r"^\s*(NONVSAM|CLUSTER|DATA|INDEX|ALIAS|GDG BASE|USERCATALOG)\s+-+\s+(\S+)", re.M)
DSN = re.compile(r"^[A-Z@#$][A-Z0-9@#$.\-]{0,43}(\([A-Z@#$][A-Z0-9@#$]{0,7}\))?$")


def listcat_jcl(level: str) -> str:
    return "\n".join([HEAD.format(name="LABLCAT"), "//LC EXEC PGM=IDCAMS", "//SYSPRINT DD SYSOUT=*",
                      "//SYSIN DD *", f"  LISTCAT LEVEL({level}) NAME", "/*"])


def show_jcl(dsn: str) -> str:
    """Runs as HERC02: the online bank's files are closed to jobs without a user (D-052)."""
    return "\n".join([HEAD.format(name="LABSHOW") + ",", "//             USER=HERC02", "//P EXEC PGM=IEBGENER", "//SYSPRINT DD SYSOUT=*",
                      "//SYSIN DD DUMMY", f"//SYSUT1 DD DSN={dsn},DISP=SHR", "//SYSUT2 DD SYSOUT=Z"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["list", "show"])
    ap.add_argument("name")
    a = ap.parse_args()
    name = a.name.upper()
    if not DSN.match(name):
        print(f"error: invalid dataset name {name}", file=sys.stderr)
        return jobs.USAGE
    try:
        run = jobs.submit_and_wait(listcat_jcl(name) if a.action == "list" else show_jcl(name), 120)
    except (OSError, lock.LockTimeout) as e:
        print(f"mainframe unreachable: {e}", file=sys.stderr)
        return jobs.INFRA
    except jobs.JobTimeout as e:
        print(f"timeout: {e}", file=sys.stderr)
        return jobs.TIMEOUT
    if a.action == "list":
        for kind, dsn in ENTRY.findall(run.job.text):
            print(f"{kind:<12} {dsn}")
    else:
        print(run.job.report or "", end="")
    code = jobs.exit_code(run)
    summary = jobs.describe(run) if code else f"{jobs.describe(run).splitlines()[0]}  evidence: {run.output}"
    print("\n".join("# " + line for line in summary.splitlines()), file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
