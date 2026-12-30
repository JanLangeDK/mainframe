"""What every use case receives and returns."""
from dataclasses import dataclass, field, replace

from ..domain import policies
from ..domain.model import DayState
from ..infrastructure.datastore import DataStore
from ..reporting.report import Report


class Abend(Exception):
    """The job ended abnormally (STEP:CODE, then the steps not run); only its recorded stage is kept."""


@dataclass
class Job:
    store: DataStore
    date: str
    settings: dict[str, str]
    files: dict[str, list[str]]     # name -> 80-column cards


@dataclass
class Outcome:
    rc: int = 0
    report: Report = field(default_factory=Report)
    abends: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    log: list[str] = field(default_factory=list)


def refused(action: str, date: str, reason: str, state: DayState, skipped: list[str]) -> Outcome:
    """An operations guard refused the job (RC 16); its later steps do not run."""
    return Outcome(rc=16, skipped=skipped, log=[
        f"BKCTL {action} {date} REFUSED: {reason}",
        f"BKCTL LAST COMPLETED {state.last_completed} IN PROGRESS {state.in_progress} {state.stage}"])


def record_check(job: Job, out: Outcome, action: str, **mark: str) -> None:
    """Record a report's mark on its own (BR-O06); outside the day in progress after interest it is only logged."""
    state = job.store.day_state()
    reason = policies.day_refusal(action, job.date, state)
    if reason == policies.NO_STATE:
        out.rc = 16
        out.log += refused(action, job.date, reason, state, []).log
    elif reason:
        out.log.append(f"BKCTL {action} {job.date} NOT RECORDED: {reason}")
    else:
        job.store.save_day_state(replace(state, **mark))
        job.store.commit()
