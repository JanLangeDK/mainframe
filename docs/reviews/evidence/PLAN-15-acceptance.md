# Plan 15: batch status and reconciliation online — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 71300a3, tested as part of 6b8d124 |
| MVS programs | new: OBOPS with map OBSOPS (menu option 8); changed: OBPUB, OBHIS (list R), OBMENU, OBANK CLIST |
| Installed | staging copies a, b, c and the normal MVS |
| Decision | D-038 |

## Criteria
| Criterion | Result |
|---|---|
| Status and reconciliation equal the batch evidence; others refused | scenario `status`: 14 states reached by real jobs, each compared with the control record; the report equals BKREC; a teller is refused |
| A business day without editing JCL; no way around the safeguards | the screen starts nothing, it names the existing command; the reason is in D-038 |

## Evidence
- Plans 14 to 18 were tested together at 6b8d124: acceptance suite 39 of 39 (results/acceptance/20261230-203609), all nine recovery scenarios 117 of 117 checks, demonstration 27 screens as expected.
- No golden master changed.
- Two month ends with interest derived by hand: 25,015.14 and 25,016.85, also after interest and restore were stopped.

## Independent QA
docs/qa/plan-14-16-review.md, three rounds, passed.
Open: a failed reconciliation is seen only on the Mac (the screen says NOT RUN YET, OR FAILED); a day that fails before the backup is shown as READY.

## .NET readiness
PASS. The batch contract is unchanged. To carry over: the states and next steps in tests/online/status.json. Not to be copied: one read of the control file per session and the day started from the Mac.
