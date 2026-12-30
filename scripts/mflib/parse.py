"""Extract step results, abends, JCL errors and COBOL diagnostics from job output."""
import re
from dataclasses import asdict, dataclass, field

# IEFACTRT summary (hour is blank-padded: " 0.07.39"): "23.27.43 JOB    6  DISC06     STEP1     GO        PGM=*.DD  AB S0C7"
STEP = re.compile(
    r"^\s?\d?\d\.\d\d\.\d\d JOB\s+\d+\s+(?P<job>\S+)\s+(?P<step>\S+)\s+(?:(?P<proc>\S+)\s+)?"
    r"(?P<pgm>\S+)\s+(?:RC=\s*(?P<rc>\d{4})|AB\s+(?P<abend>[SU][0-9A-F]{3,4}))\s*$",
    re.M,
)
NOT_RUN = re.compile(r"^IEF272I \S+ (?P<step>.+?) - STEP WAS NOT EXECUTED", re.M)
JCL_ERROR = re.compile(r"^(?:.*\s)?(IEF\d{3}I\s.*JCL ERROR.*|IEF722I\s.*|IEF174I\s.*|IEFC\d{3}I\s.*|.*\bJOB NOT RUN - JCL ERROR.*)$", re.M)
IKF = re.compile(r"^\s*(?P<card>\d+)?\s+(?P<id>IKF\d{4}I)-(?P<sev>[WCEDU])\s+(?P<msg>.*?)\s*$", re.M)
RUNTIME_ERR = re.compile(r"^(?:.*[\s+])?(IKF9\d\dI .*?|\S+ +NOT CATLGD +\d.*?)\s*$", re.M)
ENDED = re.compile(r"^\s?\d?\d\.\d\d\.\d\d JOB\s+\d+\s+\$HASP395 \S+\s+ENDED", re.M)
END_OF_LOG = "JES2 JOB STATISTICS"  # what follows is the job's own output, which may quote the log of another job
SEVERITY = {"W": 4, "C": 8, "E": 12, "D": 16, "U": 16}


@dataclass
class Step:
    step: str
    proc: str | None
    program: str
    rc: int | None
    abend: str | None


@dataclass
class Result:
    steps: list[Step] = field(default_factory=list)
    not_executed: list[str] = field(default_factory=list)
    jcl_errors: list[str] = field(default_factory=list)
    diagnostics: list[dict] = field(default_factory=list)
    runtime_errors: list[str] = field(default_factory=list)
    ended: bool = False  # JES2 wrote its end message

    @property
    def max_rc(self) -> int | None:
        rcs = [s.rc for s in self.steps if s.rc is not None]
        return max(rcs) if rcs else None

    @property
    def abends(self) -> list[str]:
        return [f"{s.step}{'.' + s.proc if s.proc else ''}:{s.abend}" for s in self.steps if s.abend]

    @property
    def cut_off(self) -> bool:
        """MVS stopped (a crash) while the job ran: JES2 prints what there was, and the steps that are missing never ran."""
        return bool(self.steps) and not self.ended

    def ok(self, max_rc: int = 4) -> bool:
        return (
            self.completed() and not self.not_executed
            and not self.runtime_errors and (self.max_rc or 0) <= max_rc
        )

    def completed(self) -> bool:
        """The job ended, its steps ran with no abend and no JCL error (output datasets such as a report may exist)."""
        return bool(self.steps) and self.ended and not self.abends and not self.jcl_errors

    def report_due(self) -> bool:
        """Every step ran, so the report exists. With a skipped step (a guard refused the job) there may be none."""
        return self.completed() and not self.not_executed

    def unexpected_diagnostics(self, allowed: list[str]) -> list[str]:
        """Compiler diagnostics ('card:IKFnnnnI') not in the suite's accepted baseline."""
        return sorted({f"{d['card']}:{d['id']}" for d in self.diagnostics} - set(allowed))

    def to_dict(self) -> dict:
        return asdict(self) | {"max_rc": self.max_rc, "abends": self.abends, "ok": self.ok()}


def parse(text: str) -> Result:
    r = Result(ended=bool(ENDED.search(text.split(END_OF_LOG)[0])))
    for m in STEP.finditer(text):
        rc = int(m["rc"]) if m["rc"] else None
        r.steps.append(Step(m["step"], m["proc"], m["pgm"], rc, m["abend"]))
    r.not_executed = [m["step"].strip() for m in NOT_RUN.finditer(text)]
    r.jcl_errors = sorted({m.group(1).strip() for m in JCL_ERROR.finditer(text)})
    r.diagnostics = [
        {"card": int(m["card"]) if m["card"] else None, "id": m["id"], "severity": m["sev"],
         "level": SEVERITY[m["sev"]], "message": m["msg"]}
        for m in IKF.finditer(text)
    ]
    r.runtime_errors = sorted({m.group(1).strip() for m in RUNTIME_ERR.finditer(text)})
    return r
