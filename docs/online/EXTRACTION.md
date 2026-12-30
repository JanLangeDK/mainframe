# Extraction contract: online request to batch input (plan 07, D-030)

For every version of the application, present or future. Programs: OBEXTR (writes), OBDAYCK (compares). Test data: `tests/online/extract.json`.

| Batch input (TRANREC) | Columns | From the request (PENDREC) |
|---|---|---|
| TR-ID | 1-12 | PN-ID, unchanged: the identity of the transfer in batch, history and rejects |
| TR-DATE | 13-20 | the business date of the extract (also stored in PN-BUS-DATE) |
| TR-TYPE | 21-23 | constant `XFR` |
| TR-ACCT | 24-33 | PN-ACCT (from) |
| TR-TO-ACCT | 34-43 | PN-TO-ACCT (to) |
| TR-AMOUNT | 44-54 | PN-AMOUNT, 11 digits in cents, no sign, no point |
| TR-CHANNEL | 55-56 | constant `ON` |
| TR-TEXT | 57-80 | PN-TEXT |

User, terminal and submission time stay in the request only.

## Rules
1. Requests with status P or E are taken, in order of PN-ID, and get status E and the business date. A and R are never taken.
2. No extract while a day is in progress, for a completed day, or while an earlier completed day still waits for its results or balances.
3. A day opens only if its validated input (accepted and rejected together, in input order) is exactly the cards of its E requests.
4. An interrupted extract is repeated as a whole. It takes the same requests under the same ids.

## For a modern version
Taking a request and writing its input can be one database transaction there; then rule 3 cannot fail. Keep what is visible (statuses, ids,
dates, one result per request) and rules 1 and 2. The refuse-and-repeat procedure is specific to the mainframe, not a business rule.
