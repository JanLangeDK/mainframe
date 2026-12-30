# Plan 14: history, statements and exceptions online — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 033a1b6, tested as part of 6b8d124 |
| MVS programs | new: OBHIS with map OBSHIS (menu option 7), OBPUB, jobs OBRPTIN, OBRPTX, OBRPTR, file REPORTS; changed: OBMENU, OBVIEW, OBDONE |
| Installed | staging copies a, b, c and the normal MVS |
| Decision | D-037 |

## Criteria
| Criterion | Result |
|---|---|
| Posted and rejected transactions and the statement, equal to the batch output | scenario `history`: every history line is a line of the printed statement, every exception line equals BKEXC, for three days |
| Viewing changes nothing; the rest still works | requests and balances compared before and after; complete suite |

## Evidence
- Plans 14 to 18 were tested together at 6b8d124: acceptance suite 39 of 39 (results/acceptance/20261230-203609), all nine recovery scenarios 117 of 117 checks, demonstration 27 screens as expected.
- No golden master changed.
- The view stays closed when the history is not completely loaded (scenario `refresh`, nine stops).

## Independent QA
docs/qa/plan-14-16-review.md, three rounds, passed. A rejected request without an owner is now shown to a supervisor only; no test creates such a request.
Open: a list has at most 60 pages, so a single day with more than 900 lines for one account is complete only in print. A full file REPORTS was not tried, only the job that enlarges it.

## .NET readiness
PASS. The batch contract is unchanged. To carry over: rules and cases of tests/online/history.json, who may see a rejected request, and that results are published together with the balances. Not to be copied: REPORTS and its page limit.
