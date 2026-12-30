# Status and freshness contract of the online view (plan 08, D-030, D-031)

For every version of the application. Test data: `tests/online/refresh.json`, `tests/online/extract.json`;
roles and refusals: `tests/online/access.json` (D-033).

## Life of a request
| Status | Shown as | Meaning | Next |
|---|---|---|---|
| I | NOT RECORDED YET | only a number was issued; it belongs to one user (plan 10); the batch ignores it | P, or expires when it is archived |
| P | PENDING | recorded, no balance changed | E |
| E | IN BATCH | taken into a business day, result not published | E (taken again), A, R, or P if the completed day shows no result |
| A | POSTED | posted on that business day; the balances shown include it | final |
| R | REJECTED | not posted, with the rule that refused it | final |

## Types of request (plan 13, D-036)
XFR transfer, DEP deposit, WDL withdrawal, with the same life, owner rules and numbers. A deposit counts as pending in, a withdrawal as pending out. The type
belongs to the number and never changes. Test data: `tests/online/cash.json`.

## History, statements and exceptions (plan 14, D-037)
Published together with balances and status, so they never show a day that the balances do not include. Posted movements for everyone who may see the account, rejected
requests for their owner and a supervisor, exceptions for a supervisor. A statement exists only after a processed month end. Test data: `tests/online/history.json`.
**Limits of this platform, not to copy:** shortened text, 60 pages, ready-made lines instead of a query.

## Batch status (plan 15, D-038)
Two independent facts: how far the batch is (last completed day, day in progress, stage, checks) and which day the online view shows. They differ between commit and publishing.
**Limits of this platform, not to copy:** state read once per session, no start of the day from the screen (whether a new version offers it is the user's decision: `modernization/online/CONTRACT.md`, Operator).

## How long a request is current, and what an inquiry reads (plan 11, D-034)
Test data: `tests/online/archive.json`, used by `tests/online/volume.py`.
- **Current:** every request with status P or E, and every A, R and unused number of the last completed business day. **May be archived:** A, R and unused
  numbers of earlier days. An unused number carries the day of the balances shown when it was issued.
- **By number:** a request is found for ever, current or archived, with the same owner rules. An archived unused number has expired and cannot be used.
- **By account:** the inquiry covers current requests only. It reads at most 20,000 records. Above that: the balance with its day, no totals and no list.
- A request is always in at least one of the two places. Here this holds for a failed step and for a crash of Hercules, not for a power failure of the Mac (D-032).
  A modern version must guarantee it without exception. Totals never depend on the move, because only P and E count.
- **Business rules to keep:** what is current, search by number for ever, expiry of unused numbers, no partial totals.
  **Limits of this platform, not to copy:** the read limit, the separate file, no archiving while the application is in use. A database with an index on
  account and status needs none of them.

## State of the view
| State | When | A teller sees |
|---|---|---|
| Open, business day D | results and balances of D are published and checked | balances after D, with the date, and every status |
| Open, no day yet | start data | balances as loaded |
| Open, D completed but not published | the batch has closed D, publishing has not begun | balances after the day before, with its date; requests of D IN BATCH |
| Closed | publishing D has begun and is not finished | only that balances are being updated: no balance, status or new transfer |

## Guarantees
1. A status A is never shown beside a balance without that posting, and never the reverse.
2. Every balance is shown with the business day it belongs to.
3. Publishing can be repeated at any time for the last completed day. It posts nothing and never changes A or R.
4. No later day is extracted or opened until D is published.

## For a modern version
Results and balances can be published in one transaction; the closed state then disappears. Keep guarantees 1 to 4 and the visible day.
