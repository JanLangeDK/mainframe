"""Compile, link and run cobol/ACCTSUM.cbl on MVS with the hidden input; the report must equal expected.txt.
Compiler warnings are recorded but do not fail the check (their card numbers depend on the solution)."""
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from mflib import cobol, config, jobs, report  # noqa: E402

HIDDEN = Path(__file__).parent / "hidden"
src = (config.REPO / "cobol/ACCTSUM.cbl").read_text()
jcl = cobol.build_jcl("EVACCSUM", src, cobol.load_copybooks(src, config.REPO / "banking/copybooks"),
                      inputs={"ACCTIN": (HIDDEN / "input.dat").read_text()}, outputs=["RPTOUT"])


def check() -> int:
    run = jobs.submit_and_wait(jcl, 600)
    d = report.diff(report.lines((HIDDEN / "expected.txt").read_text()), report.lines(run.job.report or ""))
    print(jobs.describe(run))
    print("diagnostics:", run.result.unexpected_diagnostics([]))
    print("\n".join(d) or "report matches")
    return jobs.OK if run.result.ok() and run.job.report is not None and not d else jobs.FAILED


sys.exit(jobs.guarded(check))
