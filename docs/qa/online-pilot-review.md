# QA review: online banking pilot on KICKS (2026-12-29)

Reviewer: restricted `qa` agent (read-only), three rounds. Last verdict (6cc7490): **PASS WITH FINDINGS**, no critical or high
finding open. Every defect below was reproduced on MVS with a failing test before it was fixed, except where stated.

Passed in round 1 without findings: licence, security (31 listeners on loopback), BMS maps, VSAM definitions,
recovery of the tested cases, reconciliation recalculated by hand.

| Id | Sev | Finding | Resolution |
|---|---|---|---|
| C1 | critical | OBDONE for a day repeated after the next day's extract: transfer posted twice | f6e3f1b, scenario `guards` |
| H1 | high | mistyped date in the extract blocks all transfers for good | f6e3f1b |
| H2 | high | 12-digit amount recorded as a small amount (100,000,000,001 became 1.00) | f6e3f1b |
| M1 | medium | INSTALL.md missed the unpack step | fixed; installation from zero not rehearsed |
| M2 | medium | session killed with an open file: not tested | VERIFY added before every job; effect unproven, needs an operator cancel |
| M3 | medium | inquiry reads all requests | measured, limit in POC.md |
| M4, M5, L3 | medium, low | forgotten session blocks the batch; restore not rehearsed; no authorisation | accepted for the pilot, in POC.md |
| L1, L2, L4, L5 | low | control record shown as a request; wrong message; test driver; documents | fixed |
| N1 | medium | jobs of two days mixed up plus a forgotten OBDONE: posted twice | 6cc7490 |
| N2 | medium | the same with an earlier day: request stuck for good | 6cc7490 |
| N3-N5, L6 | low | timings not saved; wording; 7-digit date; unit tests | fixed or stated |
| R3-1 | medium | extract for one day, batch for a later one: request stuck for good | OBDAYCK also reads PENDING |
| R3-2 | medium | BKPOST run twice as a single job doubles transfers; reconciliation compares only the total, so it passes (found by reading, not run) | **open**: core batch, needs a decision; `day` and `--restart` are not affected |
| R3-3 | low | BKPOST before the day is opened, then skipped: OBSTAT would not notice | open, single jobs only |
| R3-4 | low | "second user waits" not stored; endless loops in the test driver | fixed |

Not verified: a session killed from outside; more than two users; abends inside OBEXTR, OBSTAT or the refresh; PENDING full;
damaged control record; OBSTAT "returned to pending" path; installation from zero; restore of the backup.
