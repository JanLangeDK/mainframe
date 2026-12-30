# Status and freshness contract of the online view (plan 08, D-030, D-031)

For every version of the application. Test data: `tests/online/refresh.json`, `tests/online/extract.json`;
roles and refusals: `tests/online/access.json` (D-033).

## Life of a request
| Status | Shown as | Meaning | Next |
|---|---|---|---|
| I | NOT RECORDED YET | only a number was issued; it belongs to one user (plan 10); the batch ignores it | P, or stays |
| P | PENDING | recorded, no balance changed | E |
| E | IN BATCH | taken into a business day, result not published | E (taken again), A, R, or P if the completed day shows no result |
| A | POSTED | posted on that business day; the balances shown include it | final |
| R | REJECTED | not posted, with the rule that refused it | final |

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
