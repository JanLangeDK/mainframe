"""Generate compile / link / go JCL for ANSI COBOL-68 (IKFCBL00) on TK5."""
import re
from pathlib import Path

COPY = re.compile(r"\bCOPY\s+([A-Z@#$][A-Z0-9@#$]{0,7})\b")
COB_PARM = "SIZE=2048K,BUF=1024K"


def copy_members(source: str) -> list[str]:
    """Copybook member names referenced by COPY statements (cols 8-72, non-comment)."""
    names = []
    for line in source.splitlines():
        if len(line) > 6 and line[6] in "*/":
            continue
        names += [n for n in COPY.findall(line[7:72]) if n not in names]
    return names


def update_sysin(members: dict[str, str]) -> list[str]:
    """IEBUPDTE SYSIN that adds or replaces `members`."""
    cards = ["//SYSIN    DD DATA,DLM=@@"]
    for name, text in members.items():
        cards += [f"./ ADD NAME={name}", *text.rstrip("\n").splitlines()]
    return cards + ["./ ENDUP", "@@"]


def copylib_step(members: dict[str, str]) -> list[str]:
    """IEBUPDTE step that loads `members` into the temporary PDS &&COPYLIB (passed to later steps)."""
    cards = [
        "//CPY      EXEC PGM=IEBUPDTE,PARM=NEW",
        "//SYSPRINT DD SYSOUT=*",
        "//SYSUT2   DD DSN=&&COPYLIB,DISP=(NEW,PASS),UNIT=SYSDA,",
        "//            SPACE=(TRK,(10,5,10)),",
        "//            DCB=(RECFM=FB,LRECL=80,BLKSIZE=3120)",
    ]
    return cards + update_sysin(members)


def build_jcl(jobname: str, source: str, copybooks: dict[str, str], run: bool = True,
              inputs: dict[str, str] | None = None, outputs: list[str] = ()) -> str:
    """Compile (and optionally link + run) `source`; copybooks go to a temporary PDS.

    At most one output DD: it goes to SYSOUT=Z so the report is captured exactly from PRINTER2.
    """
    if len(outputs) > 1:
        raise ValueError("at most one report output DD (captured from class Z)")
    parm = f"LOAD,LIB,SUPMAP,{COB_PARM}" if run else f"NOLOAD,NODECK,LIB,{COB_PARM}"
    proc = "COBUCLG" if run else "COBUC"
    cards = [f"//{jobname:<8} JOB (LAB),'COBOL {jobname}',CLASS=A,MSGCLASS=A,MSGLEVEL=(1,1)"]
    if copybooks:
        cards += copylib_step(copybooks)
    cards += [f"//CL       EXEC {proc},PARM.COB='{parm}'"]
    if copybooks:
        cards += ["//COB.SYSLIB DD DSN=&&COPYLIB,DISP=(OLD,DELETE)"]
    cards += ["//COB.SYSIN DD DATA,DLM=@@", *source.rstrip("\n").splitlines(), "@@"]
    if run:
        cards += ["//GO.SYSOUT DD SYSOUT=*"]
        for dd, data in (inputs or {}).items():
            if any(line.startswith("@@") for line in data.splitlines()):
                raise ValueError(f"input for {dd} has a line starting with '@@' (the instream delimiter)")
            cards += [f"//GO.{dd} DD DATA,DLM=@@", *data.splitlines(), "@@"]
        cards += [f"//GO.{dd} DD SYSOUT=Z" for dd in outputs]
    return "\n".join(cards) + "\n"


def load_copybooks(source: str, directory: Path) -> dict[str, str]:
    """Read each referenced member from `directory`/<name>.cpy (case-insensitive)."""
    files = {p.stem.upper(): p for p in directory.glob("*.cpy")}
    missing = [n for n in copy_members(source) if n not in files]
    if missing:
        raise FileNotFoundError(f"copybooks not found in {directory}: {', '.join(missing)}")
    return {n: files[n].read_text() for n in copy_members(source)}
