# Plan 03: jobs with unknown outcome — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 7235d53; suite at 67d6b5f; QA fixes fbb7131 |
| MVS programs, configuration | not changed |

## What changed
- A record is written before a deck is sent and removed when its output is saved. While one is open, every further job is refused (exit 3).
- `scripts/inflight.py`: show, resolve (from MVS output), discard --confirm. `shutdown.py` refuses with an open record; `status.py` shows it.
- An s3270 action is given up after 60 s and our own s3270 process is ended.

## Evidence
- On MVS (copy a, plan-03-timeout-demo.txt): job 8051 timed out after 3 s while running; two repeats were refused; one resolve; the dataset holds
  exactly one record. Afterwards normal jobs and the transfer demonstration ran on the same copy.
- Acceptance suite at 67d6b5f: 24/24 (results/acceptance/20261230-113210). Transfer demonstration: 27 screens as expected
  (results/staging-a/smoke/20261230-113918.txt). fbb7131: 140 unit tests; full suite repeated with plan 04.

## Independent QA: PASS WITH FINDINGS (67d6b5f)
Fixed in fbb7131: a job that finished before a restart of MVS left no trace, and the runbook then allowed a discard and a second run; status and
acceptance did not show an open record; evaluations started on a blocked mainframe; terminal teardown could raise; a stopped day left no
record of the jobs already done.
Accepted limits (RUNBOOK): `tso.py run "SUBMIT ..."` and scripts of older commits are not recorded; `resolve` calls RC 4 OK, BKREST needs 0; a
damaged record file must be removed by hand.
Not tested on MVS: Ctrl-C, binary decks, a really stalled s3270 (unit tests with fakes only).

## .NET readiness
PASS (QA): no business rule, record or report changed. Carried forward: a timeout means "outcome unknown", never "not done"; a future .NET client
needs a request id and a status query, not a retry.
