# The banking demonstration, 15 minutes

Synthetic data. The same steps run as an automatic test (`onlinetest.py demo`, values in `tests/online/demo.json`), twice from fresh data. Keys and log on: [DEMO.md](DEMO.md).

## Before the audience comes
| Step | Command on the Mac | Good when |
|---|---|---|
| Machine runs | `uv run scripts/status.py` | exit 0 |
| Fresh data. **Deletes all requests and days of the pilot** | `uv run scripts/obank.py reset --confirm` | every job OK |
| Both passwords at hand: HERC02 (steps 1 to 9) and HERC01 (step 10) | You type them, the screen does not show them | |
| Rehearsal on a copy, not on this data | `uv run scripts/staging.py run onlinetest.py demo` | all checks pass |

## The walkthrough
| No | Do | Show | Say |
|---|---|---|---|
| 1 | Log on as HERC02, `EXEC 'HERC02.OBANK.CLIST(OBANK)'` | Menu | A teller's screen of 1980s style on a real MVS |
| 2 | `4`, `ANNA`, Enter; F3 | Two accounts and her address | Search by name, only customers this teller may see |
| 3 | `1`, `0000001001`, Enter; F3 | Balance 1,500.00 | Balances are those of the last batch day |
| 4 | `1`, `0000003001`, Enter; F3 | NOT AUTHORIZED | Roles: teller and supervisor |
| 5 | `5`, `0000001001`, `100.00`; F3; `6`, `0000001001`, `25.00`; F3 | Request ids, PENDING | A request is recorded once, whatever happens to the line |
| 6 | `6`, `0000002001`, `5000.00`; F3 | PENDING | Accepted now. The batch decides about funds |
| 7 | `2`, from `0000001001` to `0000001002`, `100.50`; F3; `1`, `0000001001` | Still 1,500.00; out 125.50, in 100.00 | Nothing is posted online |
| 8 | F3, F3, log off. On the Mac: `uv run scripts/obank.py day 20261231` | Every job OK, about 20 s | Validation, backup, posting, interest, reconciliation, statements, commit |
| 9 | Log on again; `7`, `0000001001`, Enter. Then account `0000002001`; then `0000001002` with LIST `S` | History; REJECTED P03 NO FUNDS; statement with closing balance 25,102.22 | It survived log off; 1.72 is one day of interest, paid at the month end |
| 10 | F3, F3, log off. Log on as HERC01; `8`; F3; `7` with LIST `R` | Last completed day 20261231; all checks PASS | A supervisor sees the state of the batch and its proof |

At the end: 1001 1,474.50, 1002 25,102.22, 2001 50.00, 3001 1,000.00. The next day must be in January 2027.

## Three minutes more: the blind experiment
The picture and the first table of [BLIND-MODERNIZATION.md](../BLIND-MODERNIZATION.md), then on the Mac:

| Do | Show | Say |
|---|---|---|
| `uv run scripts/build.py show build-20270101-124740 EX-08` (only on the author's Mac; elsewhere `uv run scripts/build.py control`) | A posting stops in the middle, the day is restored and posted again: 80.00 and 60.00 | An AI built this from the contract alone; it never saw the COBOL |
| The same with `EX-25a` | A restore without confirmation is refused | The old bank does not ask. The owner wanted it otherwise |

Say also: one small part, one run, and the contract needed a second reader and a person.

## If it goes wrong
The table at the end of [DEMO.md](DEMO.md) has every message. The three that matter in front of people:
- Line lost after Enter: log on with `HERC02 RECONNECT`, option 3 with the request id. Never type the request again first.
- `day` waits: a session is still open. End it with F3 on the menu, the job goes on.
- `day` failed. Which command follows depends on the last job shown; menu option 8 (HERC01) says it too, except in the first case, where it shows READY:
  - before BKBKUP was OK (OBEXTR, BKVAL, BKBKUP): `uv run scripts/obank.py day 20261231` again.
  - after it, up to BKCOMIT: `uv run scripts/obank.py day 20261231 --restart`. Worth showing: nothing is posted twice.
  - only OBDONE: `uv run scripts/obank.py run OBDONE --date 20261231`.

## Both banks side by side, 25 minutes
The .NET version has its own data and the same figures: [its walkthrough](../../modernization/online/DEMO.md). Prepare both ("Before" there, "Before the audience comes" here), 3270 window left, browser right.

| Do | 3270 | Browser | Say |
|---|---|---|---|
| Enter | steps 1 to 7 | steps 1 to 7 | Same accounts, same amounts, same refusals |
| Compare | `0000001001`: 1,500.00, out 125.50, in 100.00 | the same | Nothing is posted yet in either |
| Business day | step 8, about 20 s | step 8, under a second | The same jobs in the same order |
| Compare | steps 9 and 10 | steps 9 and 10 | 1,474.50, 25,102.22, 50.00, 1,000.00 and every check PASS in both; the browser also lists the check of every single account, MVS prints that one only when it fails |
| Alone | leave MVS as it is | stop the web program, start it again, open `0000001001` | The .NET bank needs no mainframe and keeps its data |

What is the same and what differs on purpose: [COMPARISON.md](COMPARISON.md).

Not in the demonstration because it does not exist: opening accounts or customers online, and starting the batch from the screen (D-038).
