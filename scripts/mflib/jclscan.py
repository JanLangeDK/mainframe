"""Deterministic scanner for the lab's JCL templates: jobs, steps, DD statements, instream control cards, and the
dataset access of each step (read, write, update, create, delete), resolved from the program's OPEN modes or the
utility's conventions. Facts only."""
import re
from dataclasses import dataclass, field
from pathlib import Path

UTILITIES = {"SORT", "IEBGENER", "IDCAMS", "IEFBR14", "IEBCOPY", "IEWL", "IKFCBL00", "IFOX00"}


@dataclass
class DD:
    name: str
    line: int
    dsn: str | None = None
    disp: str | None = None
    sysout: str | None = None
    instream: list[str] = field(default_factory=list)
    dummy: bool = False
    concatenated: bool = False  # unnamed DD continuing the previous one


@dataclass
class Step:
    name: str
    line: int
    pgm: str
    cond: str | None = None
    dds: list[DD] = field(default_factory=list)


@dataclass
class Job:
    name: str
    path: str
    comments: list[tuple[int, str]] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    placeholders: list[str] = field(default_factory=list)


def statements(text: str):
    """(line, name, operation, operands) for JCL statements (continuations joined), plus instream data lines
    yielded as (line, None, 'DATA', text) and comments as (line, None, 'COMMENT', text)."""
    lines = text.splitlines()
    i, data_end, data_only = 0, None, False
    while i < len(lines):
        raw, n = lines[i], i + 1
        if data_end is not None:
            if raw.startswith(data_end) or (data_end == "/*" and not data_only and raw.startswith("//")):
                data_end = None  # a delimiter line is skipped below (it does not start with //)
            else:
                yield n, None, "DATA", raw
                i += 1
                continue
        if raw.startswith("//*"):
            yield n, None, "COMMENT", raw[3:].strip()
            i += 1
            continue
        if not raw.startswith("//"):
            i += 1
            continue
        body = raw[2:71]
        name = body[:body.find(" ")] if not body.startswith(" ") else ""
        rest = body[len(name):].strip()
        op, _, operands = rest.partition(" ")
        operands = operands.strip()
        while operands.endswith(",") and i + 1 < len(lines) and lines[i + 1].startswith("// "):
            i += 1
            operands += lines[i][2:71].strip()
        operands = operands.split(" ")[0] if not operands.startswith("'") else operands
        yield n, name, op, operands
        if op == "DD" and (operands in ("*", "DATA") or operands.startswith(("*,", "DATA,"))):
            m = re.search(r"DLM=(\S{2})", operands)
            data_end = m[1] if m else "/*"
            data_only = operands.startswith("DATA")  # DD DATA ends only at its delimiter, DD * also at //
        i += 1


def keyword(operands: str, key: str) -> str | None:
    """Value of KEY= in an operand list, parentheses kept together."""
    m = re.search(rf"(?:^|,){key}=(\([^()]*(?:\([^()]*\)[^()]*)*\)|[^,]+)", operands)
    return m[1] if m else None


def scan_job(path: Path) -> Job:
    text = path.read_text()
    job = Job(path.stem, str(path), placeholders=sorted(set(re.findall(r"\{([A-Z0-9]+)\}", text))))
    step, dd = None, None
    for n, name, op, operands in statements(text):
        if op == "COMMENT":
            job.comments.append((n, operands))
        elif op == "JOB":
            job.name = name
        elif op == "EXEC":
            pgm = keyword(operands, "PGM") or operands
            step = Step(name, n, pgm, keyword(operands, "COND"))
            job.steps.append(step)
        elif op == "DD" and step:
            dd = DD(name or (dd.name if dd else ""), n, keyword(operands, "DSN"), keyword(operands, "DISP"),
                    keyword(operands, "SYSOUT"), dummy=operands.startswith("DUMMY"), concatenated=not name)
            step.dds.append(dd)
        elif op == "DATA" and dd:
            dd.instream.append(operands)
    return job


def disp_parts(disp: str | None) -> tuple[str, str]:
    """(status, normal disposition) from DISP=, e.g. (NEW,CATLG) -> ('NEW', 'CATLG'); default status NEW."""
    if not disp:
        return "NEW", ""
    parts = disp.strip("()").split(",") + ["", ""]
    return parts[0] or "NEW", parts[1]


def dataset_base(dsn: str) -> tuple[str, str | None]:
    """('HERC02.BANK.HIST', '+1') for 'HERC02.BANK.HIST(+1)'; members (LIB(MEM)) and &&X kept whole."""
    m = re.match(r"(.+?)\(([+-]?\d+)\)$", dsn)  # a member name is not a generation
    return (m[1], m[2]) if m else (dsn, None)


def access(step: Step, program=None) -> list[dict]:
    """Dataset access of one step: {dd, dsn, generation, access, how, line}. `program` is the scanned COBOL
    program (cobolscan.Program) when the step runs one; its OPEN modes decide read/write per DD name."""
    out = []
    modes = {}
    if program:
        dd_of = {fd: f["dd"] for fd, f in program.files.items()}
        for o in program.opens:
            modes.setdefault(dd_of.get(o["file"]), set()).add(o["mode"] + ("?" if o["conditional"] else ""))
    idcams = " ".join(" ".join(d.instream) for d in step.dds if d.name == "SYSIN") if step.pgm == "IDCAMS" else ""
    for d in step.dds:
        if not d.dsn or d.name == "STEPLIB" or d.dsn.startswith(("SORT.", "SYS1.")):
            continue
        status, normal = disp_parts(d.disp)
        base, gen = dataset_base(d.dsn)
        how, kind = disposition_access(step.pgm, d.name, status, normal, modes, idcams)
        out.append({"dd": d.name, "dsn": base, "generation": gen, "access": kind, "how": how, "line": d.line,
                    "disp": d.disp, "deleted": normal == "DELETE"})
    pattern = r"(INDATASET|OUTDATASET|VERIFY DATASET|DELETE|DEFINE GDG|DEFINE CLUSTER)\s*\(?\s*(?:NAME\()?([A-Z0-9.]+)"
    for verb, dsn in re.findall(pattern, idcams):
        kind = {"INDATASET": "read", "OUTDATASET": "write", "VERIFY DATASET": "verify", "DELETE": "delete",
                "DEFINE GDG": "create", "DEFINE CLUSTER": "create"}[verb]
        out.append({"dd": None, "dsn": dsn, "generation": None, "access": kind, "how": f"IDCAMS {verb}",
                    "line": step.line, "disp": None, "deleted": verb == "DELETE"})
    return out


def disposition_access(pgm, dd, status, normal, modes, idcams) -> tuple[str, str]:
    """(evidence, access) for one DD: create from DISP=NEW, else program OPEN mode or utility convention;
    DISP=(MOD,DELETE) on an IEFBR14 step is a pure delete (the lab's scratch idiom)."""
    if normal == "DELETE" and pgm == "IEFBR14":
        return f"DISP={status},DELETE", "delete"
    if pgm == "IEFBR14" and status == "NEW":
        return f"DISP=(NEW,{normal}) IEFBR14", "create-empty"
    if dd in modes:
        kind = open_access(modes[dd])
        how = f"OPEN {'/'.join(sorted(modes[dd]))}" + (" (? = inside an IF)" if any("?" in m for m in modes[dd]) else "")
        if kind == "write" and status in ("NEW", "MOD"):
            kind = {"NEW": "create", "MOD": "append"}[status]
        return how, kind
    convention = utility_access(pgm, dd, idcams)
    if status == "NEW":
        return f"DISP=NEW ({pgm} {dd})", "create"
    if status == "MOD":
        return f"DISP=MOD ({pgm} {dd})", "append" if convention != "read" else "read"
    if convention:
        return f"{pgm} {dd} convention", convention
    return f"DISP={status}", "read" if status == "SHR" else "unresolved"


def open_access(modes: set[str]) -> str:
    """Access implied by the OPEN modes a program uses on one file; a mode ending in '?' is an OPEN inside an IF."""
    sure = {m for m in modes if not m.endswith("?")}
    if sure != modes and sure == {"INPUT"}:
        return "read+conditional-write"
    modes = {m.rstrip("?") for m in modes}
    if "I-O" in modes:
        return "update"
    if "OUTPUT" in modes and "INPUT" not in modes:
        return "write"
    if modes == {"INPUT"}:
        return "read"
    return "read+write"


def utility_access(pgm: str, dd: str, idcams: str) -> str | None:
    """Conventional access of a utility DD: SORTIN/SORTOUT, SYSUT1/SYSUT2, IDCAMS INFILE/OUTFILE."""
    if pgm == "IDCAMS":
        if f"OUTFILE({dd})" in idcams:
            return "write"
        if f"INFILE({dd})" in idcams:
            return "read"
        return None
    return {("SORT", "SORTIN"): "read", ("SORT", "SORTOUT"): "write", ("IEBGENER", "SYSUT1"): "read",
            ("IEBGENER", "SYSUT2"): "write"}.get((pgm, dd))
