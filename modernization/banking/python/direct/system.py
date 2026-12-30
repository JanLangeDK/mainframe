"""Just enough of MVS for the direct translation: catalogued datasets (fixed-length records in files), GDGs,
dispositions, space limits, SORT, and a job runner with COND step logic."""
import re
from dataclasses import dataclass, field
from pathlib import Path

from records import Abend

RECORDS_PER_TRACK = 190  # emulation, see modernization/banking/CONTRACT.md


def ebcdic(b: bytes) -> bytes:
    return b.decode("latin-1").encode("cp037")


class Catalog:
    """Datasets as files under the data directory: HERC02.BANK.X -> X, generation n of G -> G.GnnnnV00."""

    def __init__(self, root: Path, prefix: str = "HERC02.BANK."):
        self.root, self.prefix = root, prefix
        root.mkdir(parents=True, exist_ok=True)

    def path(self, dsn: str) -> Path:
        return self.root / dsn.removeprefix(self.prefix)

    def generations(self, base: str) -> list[str]:
        name = base.removeprefix(self.prefix)
        return sorted(self.prefix + p.name for p in self.root.glob(f"{name}.G*V00"))

    def resolve(self, dsn: str) -> list[str]:
        """Concrete datasets for a DSN: G(0) / G(-n) a generation; a GDG base every generation, newest first."""
        m = re.fullmatch(r"(.+)\((0|-\d+)\)", dsn)
        if m:
            return [self.generations(m[1])[int(m[2]) - 1]]
        if self.gdg(dsn).exists():
            return list(reversed(self.generations(dsn)))
        return [dsn]

    def gdg(self, base: str) -> Path:
        """The GDG base entry: a file holding the generation limit."""
        return self.path(base + ".GDG")

    def new_generation(self, base: str, limit: int) -> str:
        gens = self.generations(base)
        n = int(gens[-1][-7:-3]) + 1 if gens else 1
        for old in gens[:max(0, len(gens) + 1 - limit)]:
            self.path(old).unlink()
        return f"{base}.G{n:04d}V00"

    def read(self, dsn: str, lrecl: int) -> list[bytes]:
        data = self.path(dsn).read_bytes()
        return [data[i:i + lrecl] for i in range(0, len(data), lrecl)]

    def write(self, dsn: str, records: list[bytes], append: bool = False) -> None:
        with self.path(dsn).open("ab" if append else "wb") as f:
            f.write(b"".join(records))

    def exists(self, dsn: str) -> bool:
        return self.path(dsn).exists()

    def delete(self, dsn: str) -> None:
        self.path(dsn).unlink(missing_ok=True)


@dataclass
class DD:
    dsn: str | list[str] | None = None   # list = concatenation
    disp: str = "SHR"                    # SHR OLD NEW MOD
    normal: str = "KEEP"                 # KEEP CATLG DELETE PASS
    abnormal: str | None = None          # defaults to normal
    lrecl: int = 80
    space: str | None = None             # (TRK,(p,s))
    data: list[str] | None = None        # instream cards
    sysout: str | None = None
    dummy: bool = False


@dataclass
class Step:
    name: str
    run: object                          # callable(Io) -> return code
    dds: dict[str, DD] = field(default_factory=dict)
    cond: bool = False                   # run only if every earlier step ended with RC <= max_rc
    max_rc: int = 0                      # 0: COND=(0,NE); 4: COND=(4,LT)


class Io:
    """The DD statements of one running step, opened the way COBOL OPEN does."""

    def __init__(self, job: "Job", step: Step):
        self.job, self.step, self.cat = job, step, job.cat
        self.out: dict[str, list[bytes]] = {}

    def dd(self, name: str) -> DD:
        return self.step.dds[name]

    def dsns(self, name: str) -> list[str]:
        d = self.dd(name)
        names = d.dsn if isinstance(d.dsn, list) else [d.dsn]
        return [x for n in names for x in self.cat.resolve(self.job.temp(n))]

    def input(self, name: str) -> list[bytes]:
        d = self.dd(name)
        if d.data is not None:
            return [c[:80].ljust(80).encode("ascii") for c in d.data]
        if d.dummy:
            return []
        return [r for x in self.dsns(name) for r in self.cat.read(x, d.lrecl)]

    def first(self, name: str) -> bytes:
        """READ of a single-record input (80-byte card or control record); spaces at end of file."""
        return (self.input(name) or [b" " * 80])[0]

    def bus_date(self) -> str:
        """The business date YYYYMMDD from the BKDATE card."""
        return self.first("BKDATE")[:8].decode("ascii")

    def output(self, name: str) -> list[bytes]:
        """Records written in this step (flushed to the dataset at step end, or to the report)."""
        return self.out.setdefault(name, [])

    def write(self, name: str, record: bytes) -> None:
        d, buf = self.dd(name), self.output(name)
        if d.space and len(buf) >= capacity(d.space):
            raise Abend("SD37")
        buf.append(record)

    def display(self, text: str) -> None:
        self.job.log.append(text)


def capacity(space: str) -> int:
    m = re.fullmatch(r"\(TRK,\((\d+),(\d+)\)\)", space)
    return (int(m[1]) + 15 * int(m[2])) * RECORDS_PER_TRACK


class Job:
    def __init__(self, cat: Catalog, name: str):
        self.cat, self.name = cat, name
        self.rcs: list[int] = []
        self.abends: list[str] = []
        self.not_executed: list[str] = []
        self.report: list[str] = []
        self.log: list[str] = []
        self.temps: dict[str, str] = {}

    def temp(self, dsn: str) -> str:
        return self.temps.setdefault(dsn, f"TEMP.{self.name}.{dsn[2:]}") if dsn.startswith("&&") else dsn

    def run(self, steps: list[Step]) -> "Job":
        for s in steps:
            if self.abends or (s.cond and any(rc > s.max_rc for rc in self.rcs)):
                self.not_executed.append(s.name)
                continue
            io = Io(self, s)
            self.allocate(s)
            try:
                self.rcs.append(s.run(io) or 0)
                self.finish(s, io, ok=True)
            except Abend as e:
                self.abends.append(f"{s.name}:{e}")
                self.finish(s, io, ok=False)
        for t in self.temps.values():
            self.cat.delete(t)
        return self

    def allocate(self, s: Step) -> None:
        for d in s.dds.values():
            if not isinstance(d.dsn, str):
                continue
            new = d.disp == "NEW" and not d.dsn.endswith("(+1)")
            if new or (d.disp == "MOD" and not self.cat.exists(self.temp(d.dsn))):
                self.cat.write(self.temp(d.dsn), [])

    def finish(self, s: Step, io: Io, ok: bool) -> None:
        for name, d in s.dds.items():
            records = io.out.get(name)
            if d.sysout == "Z" and records is not None:
                self.report += [r.decode("ascii").rstrip() for r in records]
                continue
            dsn = d.dsn if isinstance(d.dsn, str) else None
            disposition = d.normal if ok else (d.abnormal or d.normal)
            if dsn and dsn.endswith("(+1)"):
                if records is not None and disposition != "DELETE":
                    self.cat.write(self.cat.new_generation(dsn[:-4], self.gdg_limit(dsn[:-4])), records)
                continue
            if dsn and records is not None:
                self.cat.write(self.temp(dsn), records, append=d.disp == "MOD")
            if dsn and disposition == "DELETE":
                self.cat.delete(self.temp(dsn))

    def gdg_limit(self, base: str) -> int:
        return int(self.cat.gdg(base).read_text())

    @property
    def max_rc(self) -> int:
        return max(self.rcs, default=0)


def sort(io: Io, keys: list[tuple[int, int]]) -> int:
    """SORT FIELDS=(p,l,CH,A,...): EBCDIC ascending on each (1-based position, length), stable."""
    records = io.input("SORTIN")
    records.sort(key=lambda r: tuple(ebcdic(r[p - 1:p - 1 + n]) for p, n in keys))
    for r in records:
        io.write("SORTOUT", r)
    return 0


def iebgener(io: Io) -> int:
    for r in io.input("SYSUT1"):
        io.write("SYSUT2", r)
    io.output("SYSUT2")
    return 0


def iefbr14(io: Io) -> int:
    return 0


class Ksds:
    """VSAM KSDS through the ISAM interface: sequential READ, random READ by NOMINAL KEY, REWRITE of the last record
    read. Updates go to the dataset when the step ends (also after an abend: completed REWRITEs stay)."""

    def __init__(self, io: Io, dd: str, key_offset: int, key_length: int, update: bool = False):
        self.io, self.dd, self.key = io, dd, slice(key_offset, key_offset + key_length)
        self.records = [bytearray(r) for r in io.input(dd)]
        self.index = {bytes(r[self.key]): i for i, r in enumerate(self.records)}
        self.pos, self.last = 0, None
        if update:
            io.out[dd] = self.records  # flushed by Job.finish

    def read_next(self) -> bytes | None:
        """READ ... AT END: None at end of file."""
        if self.pos >= len(self.records):
            return None
        self.last = self.pos
        self.pos += 1
        return bytes(self.records[self.last])

    def read_key(self, key: str) -> bytes | None:
        """READ with NOMINAL KEY ... INVALID KEY: None when the key does not exist."""
        i = self.index.get(key.encode("ascii"))
        self.last = i
        return bytes(self.records[i]) if i is not None else None

    def rewrite(self, record: bytes) -> bool:
        """REWRITE: only the record of the last READ (else IKF111I exceptional I/O condition, False)."""
        if self.last is None or bytes(self.records[self.last][self.key]) != record[self.key]:
            self.io.display("IKF111I EXCEPTIONAL I/O CONDITION")
            return False
        self.records[self.last][:] = record
        return True
