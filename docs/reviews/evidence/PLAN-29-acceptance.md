# Plan 29: better evaluation tools — accepted 2027-01-01

**Result: a run that does not finish fails whatever code it left, four ways of working differ in one thing each, and grades are given to random numbers before the key is opened.** No paid run was made, and no model was compared.

| Item | Value |
|---|---|
| New | `scripts/mflib/evalvariants.py`, commands `variants` and `unblind`, T11 and T12 version 2 with a known wrong solution each, rubric version 2, skill `dotnet-bank` |
| Start / suite / final code | c893950 / a287625 / d36e305. Between the last two only evaluation tools, their tests and documents changed |
| Paid runs | none |
| MVS | see "Incident". No configuration change |

## Criteria
| Criterion | Result |
|---|---|
| Tests cover timing, refused and unknown calls, teardown, restrictions, redaction; leftover code cannot pass | unit tests (263 pass) and `evaluate.py probe`: every leak refused or flagged (results/plan29/probe.txt) |
| Revised tasks discriminate; old validation kept | T11 and T12: reference passes, nothing and the wrong solution fail (validate.txt). Also validated again: T03, T04, T06, T07, T09 (validate-others.txt), T08 (validate-T08.txt), and on staging copies T01, T02 and T05. T10 stays retired |
| QA validates the variants and blind grading; E optional | A to D work as defined with the real Claude Code and a scripted model (variants.txt). E is unavailable: no second model was approved |

## Blind grading, tried on four control runs
| Task | Wrong solution | Reference |
|---|---|---|
| T11 | 5/10 | 7/10 |
| T12 | 4/10 | 8/10 |

The key could not be opened before the fourth grade. The grader named the fault of both wrong solutions. **It was not fully blind**, and said so: the pairs were nearly equal, and a helper of a working session gets the project notes.
Since then the grader has to be a session outside the project. That has not been tried: it is a paid run. A second batch, `plan29-trial2`, was made with the new layout and not graded.

## Incident: test jobs on the normal MVS (D-048)
On 2027-01-01, 00:50 to 01:01, a validation of T05 started by mistake ran on the normal MVS: jobs 8036 to 8269.
- **Changed:** the batch test data (HERC02.BANK.*) was deleted and loaded again; a day is left in progress. The programs were built again from the same source. The data from before is gone; it came from a test of 2026-12-30.
- **Not changed:** the online bank (HERC02.OBANK.*) and everything else. Confirmed by the reviewer from the job output.
- **Cause:** an exception from the time before the staging copies let an evaluation delete this data without asking.
- **Repair:** the run was stopped between two jobs. The exception is gone, and evaluations with MVS are refused on the normal MVS. The validations on staging afterwards put no job on it.
- **Open:** before the next use of the batch bank there, `bank.py reset --confirm` (HANDOFF).

## Evidence
- results/plan29/ (also normal-mvs/ for the incident).
- Acceptance suite at a287625: **53 of 53** (results/acceptance/20270101-010704). At d36e305: 263 unit tests, offline check, probe, variants, T11 and T12.
- Demonstrations: 3270 with a transfer, 27 screens (results/staging-a/smoke/20270101-013556.txt); .NET bank `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering.

## Independent QA
docs/qa/plan-29-review.md: twice PASS WITH FINDINGS, the second time only low ones. N2 to N5 were fixed in d36e305 and not reviewed again.

## Limits
- The proof of the variants shows what each can do, not what a real model does with it. Helpers of helpers were not tried.
- The tools enforce the order of grading; they cannot stop somebody who reads the run folders. Words are replaced in reports and documents, not in code.
- Ending leftover processes finds those that work in the sandbox, also a person's shell there, and not one that changed to another folder.
- A time limit under one minute is told to the agent as 0. No task has one.
- The rule about late requests stands in the task T12 and in the COBOL program, not in modernization/online/CONTRACT.md. The new T12 cases do not cover every moment of a stop.
- New runs of T11 and T12 cannot be compared with those of version 1.

## Show it
`uv run scripts/evaluate.py validate T11 T12`, then `blind`, `grade` and `unblind` on those runs (evaluation/README.md).
