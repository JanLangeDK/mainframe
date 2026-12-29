"""Install KICKS for TSO 1.5.0 from the original package (kept outside this repository; see docs/online/INSTALL.md).

Usage: uv run scripts/kicks.py verify              check the package against its recorded SHA-256 (no MVS)
       uv run scripts/kicks.py receive             load the XMI through reader 10C, RECV370 -> HERC02.KICKS.V1R5M0.BIGPDS
       uv run scripts/kicks.py customise [--dry-run]   what the KFIX clist does, as a batch job: put our user id and
                                                   dataset names in every shipped source library
       uv run scripts/kicks.py job LIB(MEMBER) [--set OLD=>NEW ...] [--save]
                                                   run install JCL shipped in HERC02.LIB(MEMBER) with our job card and
                                                   the given text changes (--save: only write it to results/kicks/)
Exit:  as all scripts (0 ok, 1 RC>4, 2 failure, 3 timeout, 4 unreachable, 5 usage)
"""
import argparse
import hashlib
import os
import sys
from pathlib import Path

import datasets
from mflib import config, jobs, lock, reader

PACKAGE = Path(os.environ.get("MF_KICKS", Path.home() / "mainframe/thirdparty/kicks-1.5.0/unz/kicks-tso-v1r5m0"))
XMI = PACKAGE / "kicks-tso-v1r5m0.xmi"
SHA256 = "5e77e0e5e854b18d9c23c0b4354b20d476fa51995ccf7bb7ba42a8c77709ff96"
HLQ = "HERC02"
VOLUME = "TSO002"
OUT = config.RESULTS / "kicks"
CARD = ("//{name:<8} JOB (KICKS),'KICKS INSTALL',CLASS=A,MSGCLASS=A,\n"
        "//             MSGLEVEL=(1,1),REGION=4096K,\n//             USER=HERC02\n")

RECEIVE = CARD.format(name="KIKRECV") + f"""//SCRATCH EXEC PGM=IEFBR14
//D        DD DSN={HLQ}.KICKS.V1R5M0.BIGPDS,DISP=(MOD,DELETE),
//            UNIT=SYSDA,SPACE=(TRK,0)
//LOAD    EXEC PGM=IEBGENER
//SYSPRINT DD SYSOUT=*
//SYSIN    DD DUMMY
//SYSUT2   DD DSN=&&XMI,DISP=(NEW,PASS),UNIT=SYSDA,
//            SPACE=(TRK,(225,15)),DCB=(RECFM=FB,LRECL=80,BLKSIZE=3200)
//SYSUT1   DD DATA,DLM='{{DLM}}'
{reader.BINARY}
{{DLM}}
//RECV    EXEC PGM=RECV370,COND=(0,NE)
//RECVLOG  DD SYSOUT=*
//SYSPRINT DD SYSOUT=*
//SYSIN    DD DUMMY
//XMITIN   DD DSN=&&XMI,DISP=(OLD,DELETE)
//SYSUT1   DD UNIT=SYSDA,SPACE=(TRK,(300,60))
//SYSUT2   DD DSN={HLQ}.KICKS.V1R5M0.BIGPDS,DISP=(NEW,CATLG,DELETE),
//            UNIT=SYSDA,VOL=SER={VOLUME},SPACE=(TRK,(300,60,20))
"""


# Text changes of the shipped KFIX clist for turnkey MVS (old<new<), in its order, with HERC02 as install id.
CHANGES = f"""HERC01<{HLQ}<
K.S.<{HLQ}.S.<
K.U.<{HLQ}.U.<
'K.<'{HLQ}.<
=K.<={HLQ}.<
(K.<({HLQ}.<
.S.<.KICKSSYS.<
.U.<.KICKS.<
TCP(1$)<TCP(2$)<"""
LIBRARIES = {"KICKS": "CB2 COB COBCOPY GCC INSTLIB MAPSRC OPIDS SPUFI.IN",
             "KICKSSYS": "CLIST COB COBCOPY DOC GCC INSTLIB MACLIB MAPSRC PROCLIB PROCLIBZ TESTCOB TESTGCC TESTFILE"}


def customise_jcl(update: bool) -> str:
    names = [f"{HLQ}.{mid}.V1R5M0.{lib}" for mid, libs in LIBRARIES.items() for lib in libs.split()]
    dds = "\n".join(f"//@LIB{i:02}   DD DSN={dsn},DISP={'OLD' if update else 'SHR'}" for i, dsn in enumerate(names))
    return (CARD.format(name="KIKFIX") + f"//FIX     EXEC PGM=PDSUPDTE,PARM='{'UPDATE' if update else 'CHECK'}'\n"
            f"//STEPLIB  DD DSN={HLQ}.KICKSSYS.V1R5M0.SKIKLOAD,DISP=SHR\n"
            f"//SYSPRINT DD SYSOUT=*\n//SYSTERM  DD SYSOUT=*\n{dds}\n"
            f"//SYSIN    DD DATA,DLM=@@\n{CHANGES}\n@@\n")


def verified_package() -> bytes:
    data = XMI.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"{XMI} does not match the recorded SHA-256")
    return data


def delimiter(data: bytes) -> str:
    """A two-character DLM that starts no 80-byte card of the package."""
    used = {data[i:i + 2] for i in range(0, len(data), 80)}
    return next(d for d in (a + b for a in "#$@QZ" for b in "#$@QZ") if d.encode("cp037") not in used)


def receive() -> int:
    data = verified_package()
    return jobs.run_and_report(RECEIVE.replace("{DLM}", delimiter(data)), 900, max_rc=0, binary=data)


def shipped_jcl(dsn: str, name: str, changes: list[str]) -> str:
    """The shipped member with its JOB statement replaced by ours and each OLD=>NEW applied."""
    run = jobs.submit_and_wait(datasets.show_jcl(dsn), 120)
    if jobs.exit_code(run):
        raise ValueError(jobs.describe(run))
    cards = [c.rstrip() for c in run.job.report.splitlines()]
    first = next(i for i, c in enumerate(cards) if c.startswith("//") and " JOB " in c)
    while cards[first].endswith(","):  # skip the continuation cards of the shipped JOB statement
        first += 1
    text = "\n".join(cards[first + 1:]) + "\n"
    for old, new in (c.split("=>", 1) for c in changes):
        if old not in text:
            raise ValueError(f"'{old}' not found in {dsn}")
        text = text.replace(old, new)
    return CARD.format(name=name) + text


def run_shipped(member: str, changes: list[str], save_only: bool) -> int:
    dsn = f"{HLQ}.{member}"
    name = member[member.index("(") + 1:-1]
    try:
        jcl = shipped_jcl(dsn, name, changes)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.jcl").write_text(jcl)
    print(f"JCL: {OUT / name}.jcl")
    return jobs.OK if save_only else jobs.run_and_report(jcl, 900, max_rc=0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["verify", "receive", "customise", "job"])
    ap.add_argument("member", nargs="?")
    ap.add_argument("--set", action="append", default=[], metavar="OLD=>NEW")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    if a.action == "verify":
        verified_package()
        print(f"{XMI.name}: SHA-256 OK")
        return jobs.OK
    if a.action == "receive":
        return jobs.guarded(receive)
    if a.action == "customise":
        return jobs.run_and_report(customise_jcl(not a.dry_run), 600)
    return jobs.guarded(lambda: run_shipped(a.member.upper(), a.set, a.save))


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
