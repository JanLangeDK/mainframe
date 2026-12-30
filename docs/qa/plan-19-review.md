# QA review of plan 19: contract of the independent online bank

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

# QA of plan 19, commit a4cba28 (branch plan-19, base 31ebe57): INTERIM report

**Interim verdict: do not accept yet.**
- Source review: PASS WITH FINDINGS (1 HIGH, 8 MEDIUM, 6 LOW).
- I ran no MVS check, because you told me the staging copies are busy. The final verdict is open.
- I hand back now because H1 and several MEDIUM findings need text or case changes. Those mean a new commit, and the MVS runs should be made on that one. To finish I need the new commit and a free copy.

## What I ran
| Check | Result | Evidence |
|---|---|---|
| `qarun.py a4cba28 offline` | PASS, exit 0 | results/qa/a4cba28-20261230-214926/report.json |
| `qarun.py a4cba28 modern csharp-semantic` | PASS, 19/19 | results/qa/a4cba28-20261230-215229/report.json |

**Read, not run by me**
- Your acceptance run `results/acceptance/20261230-214917`: all six modern versions 19/19, 187 unit tests OK. The MVS part was still running and had no `equivalence.py` log yet.
- Older equivalence evidence in `results/staging-{a,b,c}/equivalence`. All of it is from `31ebe57-dirty`, so it does not prove this commit:
  - 01, 02, 04, 05, 07 and 09 passed.
  - 03 crashed once, then passed.
  - 08 passed, and the half-published step really returned `closed`.
  - 06 had one failing step (14). The case then held a wrong assumption about MVS, since removed.
  - **10 has only a crash (`InvalidOperation`). I found no passing run of it.**
- The 06 failure and the crashes show that the suite can fail.

## 1. Expected answers, recalculated
All amounts, statuses, reasons and orders in the ten cases follow from the rules. I found no wrong number.

| Case | My calculation |
|---|---|
| 03 | 1001: 1500 - 100.50 + 200 - 99.50 = 1500.00. 2001: available 50 + 1000 = 1050, so 1050.01 is P03 and 1050.00 is posted; -1000 - 25 fee = -1025.00; then 0.01 > -25.00, P03. Totals: 27550.00 + 300.50 - 1275.00 = 26575.50 |
| 04 | 1455.00 / 25045.00 / 50 - 1 + 4 = 53.00 |
| 05 | 3.06 + 6.06 + 3.00 = 12.12 in 7 requests; 1512.12 / 24987.88 |
| 06 | 625/365 = 1.712329; 650/365 = 1.780822; sum 3.493151, paid 3.49. 184.5/365 = 0.505479, twice 1.010958, paid 1.01. Discarded 0.004109. 26475.00 + 1003.49 - 1.01 = 27477.48. 20270201 skips January's end: refused. 20270115: allowed |
| 07, 08, 09 | 1425 then 1400 / 25075; 1490 / 25010; 1497 / 25010 |
| 01, 02, 10 | No movement. The order of checks in 02 matches OBXFR `CHECK-INPUT`, `CHECK-AMOUNT`, `CHECK-RIGHTS`, `CHECK-ACCOUNTS` |

## Findings

### HIGH
**H1. Contract rule 4 contradicts the expected answers and the approved behaviour.**
- `modernization/online/CONTRACT.md:52`: "A refusal does not reveal whether an account, customer or request of others exists."
- The cases require the opposite for a teller:
  - 02 steps 12-13: transfer to 3001 gives `to_account_not_active`, to 9999999999 `to_account_not_found`.
  - 03 step 10 and 04 step 13: `belongs_to_another_user`, while a number nobody has gives `never_issued` (OBXFR `CHECK-OWNER`, `FIND-REQUEST`).
- D-033 and D-035 support the rule only for inquiry of an own-side account and for customer search. As written it invents a rule, and a developer who follows it fails the cases.

### MEDIUM
**M1. Rule 1 contradicts case 04 step 16.** `CONTRACT.md:48-49` says the same request again answers "already recorded". The case expects `found` for exactly that, because the adapter's `finish` stops at the option 3 screen (`kicksbank.py:154-155`). The contract also never says what "the same request" is. OBXFR `CHECK-OUTCOME` compares type, both accounts, amount **and text**.

**M2. Wrong versions that would pass all ten cases.** Each is a rule of `tests/online/*.json` or of the contract:

| A wrong version that... | Rule | Missing step |
|---|---|---|
| checks a withdrawn user on reads but not on submit or finish | access.json "also at submission"; rule 4 | case 10 has no submit/finish; the KICKS adapter also signs in again after every operator step (`kicksbank.py:65-67`), so rights cached in a session are not tested |
| shows history or `find` = posted before publishing | STATUS guarantee 1; rule 2 | 07 and 08 ask only for inquiry and status while the day is unfinished |
| hides a teller's own rejected request from his history | D-037; history.json | 03 reads it as supervisor, 08 expects `none` |
| expires every unused number, also of the last completed day | archive.json, status I "stays" | 09 tests only the old number |
| finds a name anywhere in the text, or by 7 digits | customers.json EXAMPLE, 0000000 | 01 has no such search |
| posts in order of submission, not of numbers | rule 5 | no case where the two differ and it matters |
| shows only the newest statement, or ignores the start day | history.json, status.json | `statement(month)` exists in the adapter, never used |

**M3. Observable data missing from contract and cases.**
- Customer address in the search detail (customers.json; OBCUS `BUILD-DETAIL`).
- The request's description.
- The marks reconciled, exceptions and statements in the batch status. STATUS.md names "stage, checks"; C14 is therefore only partly described.
- "Latest requests" means at most five, oldest first (OBINQ `WS-LINES`). The contract gives neither number nor order.

**M4. `balance: null` beside a refusal cannot fail on KICKS.** `inquiry` returns only `{"outcome": ...}` as soon as a message matches (`kicksbank.py:112-113`), so a balance leaked on that screen is dropped before the comparison. `access.json` has `hides` for this. The contract should oblige every adapter to report all data it received.

**M5. `any_of` in 08 step 8 lets MVS pass without the closed state.** `broken()` accepts any failure of the job (`kicksbank.py:284-287`). If OBDONE failed before OBSTAT, the old open view would match the second branch. MVS should have to answer `closed`. The `refresh` scenario does cover this separately.

**M6. The one intentional difference is justified, but unclear.** STATUS.md "For a modern version" allows it. But 08 steps 3-6 still need a day that is completed and **not** published (`last_completed` 20261202, `shown_day` null, `not_published`). A developer who reads "may publish in one transaction" as commit plus publish fails them. Say that completing and publishing stay two steps.

**M7. The reuse column promises too much.** `CONTRACT.md:13` says the code "already gives identical results".
- C03 `Rules.Available`: the inquiry shows no available amount.
- C04 `Rules.ValidationReason`: returns only V04/V05/V06, so it cannot tell `same_account` from `to_account_invalid`, nor the three amount refusals.
- C09 `Listings.History`: the BKHLIST listing of all accounts, without rejects, owners or the online order.
- C15 `Jobs.Restart`: private; reachable only through `Jobs.All["BKREST"]`. The unit test's pattern `static ...` accepts private methods.
- C07 omits `Posting.Post`, the class that really posts.
- C08, C10, C11, C12 and C13 point at code that does what is claimed.

**M8. Not buildable without questions.**
- The step vocabulary (`issue`, `finish`, `same_number`, `together`, `stop`, `interrupt`, stages, outcome words) is defined only by the KICKS adapter.
- The fault points a new version must offer for `stop` and `interrupt` are not stated.
- `operator` runs days, publishing, archiving and access changes, but C01 knows only "teller, supervisor, nobody else". Who may do this in a new version is undecided.
- Plan 19 scope item 3 requires a browser UI; the contract does not mention it.

### LOW
- L1. `kicksbank.py:242`: `str(Decimal(cents) / 100)` gives `900`, not `900.00`, for whole amounts. This can only cause a false FAIL.
- L2. `kicksbank.py:81` says fees keep no number, but fees carry the request's (03, 06). Any unknown number becomes `""`, which is also what interest expects.
- L3. No accepted 50000.00, and no second debit below zero without a second fee. The batch cases are the place that covers the rules.
- L4. 01 `by_hand` cites `docs/adr`, which has no tracked files.
- L5. The baseline manifest is of 6b8d124 and does not contain `tests/equivalence`. The v1 cases are frozen only by a new manifest; `release.py` is prepared for it.
- L6. `after_posting` and `before_publishing` return a fixed `stopped` (`kicksbank.py:281`). Acceptable, because the next status step proves the state.

## 3-4. Semantics and message mapping
- Apart from H1 and M1, I found no changed rule and no copied defect. "A refused day changes nothing" was kept as the rule when the draft assumed otherwise.
- Every message in `OUTCOMES` and `REFUSALS` that the cases use exists in the COBOL source, and the order (TO ACCOUNT before ACCOUNT) is right. An unmapped message gives `""` or an exception, so a FAIL.
- `null` cannot tell "absent" from "not reported"; for `as_of`, `day` and `in_progress` other steps demand a value. Sorted answers are used only where the order is really unknown. Lost threads lower the count and fail.

## Acceptance criteria of plan 19
| Criterion | Verdict |
|---|---|
| Every capability mapped, with reviewed expected outcomes | PARTLY: 17 rows, all expected values correct; M2, M3, M7 open |
| Fixtures verified against actual KICKS | OPEN: no run of this commit seen; case 10 has no passing run |
| No unapproved change of semantics, no omission | NOT MET: H1, M1, M3 |
| Six modern batch versions pass | MET: C# by my run, the other five by your log |
| Existing mainframe demo passes | OPEN: acceptance still running |
| No web application built | MET: the diff has only contract, cases, runner, adapter, tests, docs |

**Process point:** plan 19 requires explicit approval for Phase M. `docs/HANDOFF.md:7` still says "only after the user's approval", and I found no record of it in the commit. Please confirm it with the user and record it.

## Modernization readiness gate: NOT READY
Needed first: H1, M1, M6 and M8 corrected in the contract; the missing steps of M2 and M3 added; M4 and M5 closed.

Then, on the new commit: a full acceptance run, and from me `offline` plus `workflow` on copy c for at least 03, 06, 08, 10 and every changed case.

## Round 2

# QA of plan 19, round 2, commit f91e3b2 (branch plan-19-fix): INTERIM report

**Interim verdict: PASS WITH FINDINGS on source review and offline checks.** No HIGH is left. One MEDIUM is new, a one-line contradiction, and there are five LOW. I ran nothing on MVS; the final verdict waits for that.

## Evidence
| What | Result | Source |
|---|---|---|
| `qarun.py f91e3b2 offline`, run by me | PASS, exit 0 | results/qa/f91e3b2-20261230-222408/report.json |
| Full suite at a4cba28, read | 49 suites, all exit 0. All ten cases passed, including 10 (10/10 steps) | results/acceptance/20261230-214917/summary.json |
| First plays of changed cases, read | 03, 07 and 09 show no failed step, but the file names commit 4409fe3, so it is no proof for f91e3b2 | results/staging-c/equivalence/20261230-222309-kicks.json |
| Full suite at f91e3b2 | still running (results/acceptance/20261230-222359), not judged | - |

I have not seen a run of the new steps of 01, 06, 08 and 10, or of case 11, at this commit.

## New and changed answers, recalculated: all correct
| Case | My calculation |
|---|---|
| 01 | Addresses match `tests/banking/base/customers.txt`. EXAMPLE and 0000000 find nobody (OBCUS compares the beginning of the name, or exactly eight digits) |
| 03 | The teller sees R5 and its fee, because posted movements are for everyone who may see the account. R4 and R6 are his own rejects. Same four lines as the supervisor |
| 06 | 26003.49 x 0.025 / 365 = 1.781061; twice 3.562122, paid 3.56: 26007.05. 1026.01 x 0.18 / 365 = 0.505978; twice 1.011956, paid 1.01: -1027.02. January opens at 26003.49, also after the restart, because the restore resets the opening balance |
| 07, 08 | Before publishing: `in_batch` and no history. History from 20261202 back leaves out 20261203 |
| 09 | N2 carries day 20261203, the last completed day, so it stays usable. Its deposit is only pending, so balances do not change |
| 10 | R2 and N1 are not recorded: pending in stays 1.00 in 1 request |
| 11 | X1: 50 - 1000 = -950, fee, -975. X2: 25.00 available, P03. X3: -985, no second fee. +1 +2 +3 = -979.00. X4: 50000.00 against 25000.00, P03. Pending out 2010.00 in 3, in 6.00 in 3. The five highest of 2001 are X2, X3, X5, X6, X7. In order of recording X1 would be rejected instead, so the case does detect that error |

## Findings of round 1
| Finding | Now |
|---|---|
| H1 refusals | **Closed.** Rule 4 matches D-033, D-035, OBXFR and the cases |
| M1 same request | **Closed.** "Send again" and "open a used number" are separated; the comparison includes the text |
| M2 wrong versions that pass | **Closed.** All seven have a step. Rights remembered in a session depend on the duty that adapters keep users signed in |
| M3 missing data | **Closed.** Address, text, marks and five latest are in contract and cases |
| M4 leak beside a refusal | **Closed** for inquiry and requests |
| M5 `any_of` on MVS | **Mostly closed,** see L1 |
| M6 completing and publishing | **Closed** |
| M7 reuse column | **Closed.** Every named member is public and does what the row says |
| M8 buildable | **Closed,** except N1 and L2 |
| L1-L4 of round 1 | **Closed** |
| L5 manifest | Open until acceptance, as you say |
| L6 fixed `stopped` | Accepted as it is |

## Open findings

**N1 (MEDIUM, new). The contract says two things about starting a day from the screen.**
- `modernization/online/CONTRACT.md:103` lists "no start of a day from the screen" under "Limits of MVS, **not to copy**". So does `docs/online/STATUS.md:26`.
- The new Operator section says the opposite: the day stays a command, and buttons in the browser "would be a new right and need the user's decision".
- The Operator section is the safe reading. Remove the phrase from the limits list, and add a pointer in STATUS.md.

**LOW**
- **L1. `broken()` does not check the named step**, although your message and its docstring say so. The code tests only `if not run.result.abends`. If OBDONE abended in STAT before the view was marked, the old open view would still satisfy `any_of` in case 08. `abends` already holds entries like `REFRESH:S806`, so the step can be compared.
- **L2. The Steps table is incomplete:**
  - `history` and `statement` can also answer `account_not_authorized`.
  - `closed` is named only for `inquiry`.
  - `finish` can also give a refusal of case 02.
  - The operator's reasons and the stage words appear only in the cases.
- **L3. Rule 4 says "the account that is debited or paid into".** The to-account of a transfer is also paid into. "The account of a deposit or withdrawal, and the from-account of a transfer" would be clear.
- **L4. No case sends the same number with only the text changed.** A version that ignores the text when comparing would pass.
- **L5. `reconciled: false` is also returned when the label is not found on the screen** (`kicksbank.py`, `status`). The `true` values in case 06 limit this.

## Acceptance criteria of plan 19
| Criterion | Interim verdict |
|---|---|
| Every capability mapped, with reviewed expected outcomes | MET |
| No unapproved change of semantics, no omission | MET, once N1 is corrected |
| Fixtures verified against actual KICKS | OPEN: met for the old cases at a4cba28; the changed ones need the running suite and my own runs |
| Demo and six modern batch versions pass | MET at a4cba28 (`demo` and six times `--impl`, exit 0); to be confirmed at f91e3b2 |
| No web application built | MET: the diff changes only contract, cases, adapter, unit test and D-040 |

**Approval:** the contract and D-040 record the user's approval of plan 19 for contract and cases only. **I could not verify it.** `docs/HANDOFF.md` still says plan 19 waits for approval; update it at acceptance.

## Modernization readiness gate: NOT YET, no design obstacle left
A developer can now build and test from the contract. The gate needs:
1. N1 corrected. L1 is worth fixing in the same commit.
2. The full suite passing on the final commit.
3. My `workflow` runs on copy c: 03, 06, 08, 10 and 11.
4. The new release manifest including `tests/equivalence`.

If you correct N1 and L1, tell me the new commit together with the free copy, so that I run MVS only once.

## Round 3

# QA of plan 19, final round, commit 828d917 (branch plan-19)

**Verdict: PASS WITH FINDINGS, on one condition. My own MVS runs did not happen: the runner I may use has no `workflow` check.** No HIGH or MEDIUM is open; two LOW are new. The MVS results below come from your suite. I checked its raw output, but I did not reproduce it.

## Why the six runs on copy c are missing
- `uv run scripts/qarun.py 828d917 workflow 03-business-day --copy c` ended with exit 2: `invalid choice: 'workflow' (choose from offline, modern, online, bank, regress)`.
- The check exists only in the branch. The main tree, from which I run, is still at main.
- My guard accepts only this repository's own `scripts/qarun.py`. I did not try the copy in your p19 tree: the runner must not come from the commit under review.
- Nothing ran on copy c, so it is unchanged and free.

**To unblock:** bring the `qarun.py` change (one mapping line and one help line) to main in your normal way. I have read it: `RUNNER`, sandbox, ports and writable folders are unchanged. Then send me back for the six cases.

## Evidence
| What | Result | Source |
|---|---|---|
| `offline`, run by me | PASS, exit 0 | results/qa/828d917-20261230-232051/report.json |
| Full suite, read by me | commit 828d917, 50 suites, every exit 0 | results/acceptance/20261230-225216/summary.json |
| All eleven workflow cases, read | every step as expected: 19, 19, 22, 18, 5, 25, 22, 18, 15, 15, 13 | `equivalence.py_*.log` in the same folder |
| The six cases you named | their evidence files carry the clean commit 828d917 | results/staging-a and staging-b, `equivalence/` |

**Checked in the raw MVS output**
- **Case 06:** the BKDUMP report shows 1505.00, 26007.05, -1027.02 and 1000.00, equal to my calculation. The two refused days ended in `CHECK` with RC 16, before the extract.
- **Case 11:** the BKDUMP report shows 2001 at -979.00 and 1002 unchanged at 25000.00.
- **Case 08, half published (OBDONE, job 6730):** VERIFY and STAT ended 0000, REFRESH abended with S806, PUBLISH to VIEW were not executed. The next inquiry really answered `closed`.
- There is no `IKF9xx` in any log of the suite. In the logs of 06, 08 and 11 the only steps not OK are the intended refusals.

## Findings of round 2
| Finding | Now |
|---|---|
| N1 start of a day from the screen | **Closed.** Limits list, Operator section and STATUS.md agree |
| L1 `broken()` | **Closed.** It compares the step name; job 6730 confirms it |
| L2 steps table | **Closed,** except Q1 below |
| L3 wording of rule 4 | **Closed** |
| L4 only the text changed | **Closed.** R7 is right: 1500.00 - 46.00 = 1454.00, 25000.00 + 46.00 = 25046.00, 2001 stays 53.00 |
| L5 marks | **Closed.** An unknown mark becomes `?` and cannot pass as `false` |

## New findings, both LOW
- **Q1. The steps table names an answer that MVS does not give.** `modernization/online/CONTRACT.md`, row "history, statement", now lists `account_not_found`. `OBHIS.cbl` has no such message: a supervisor who asks for an account that does not exist gets `NO HISTORY.` or `NO STATEMENT.`, so `none`. No case tests it. Remove the word, or name it as a difference.
- **Q2. A blank customer is read as the next caption.** Beside a refusal the inquiry adapter reports `"customer": "TYPE . . . ."` (case 08, step 10). It can only cause a false FAIL, and no case asserts it.

## Acceptance criteria of plan 19
| Criterion | Verdict |
|---|---|
| Every capability mapped to a use case, with versioned and reviewed expected outcomes | **MET.** 17 rows, 11 cases; I recalculated every expected amount and found none wrong |
| Fixtures verified against actual KICKS behaviour | **MET by your suite;** my own reproduction is the open condition |
| No unapproved change of semantics, no omitted feature | **MET.** Q1 is wording only |
| Existing mainframe demo passes | **MET.** `onlinetest.py demo`, exit 0 |
| All six modern batch versions pass | **MET.** Six times exit 0 at this commit; I ran C# myself at a4cba28 |
| QA approves baseline and readiness gate | **CONDITIONAL,** see below |
| No web application in this plan | **MET.** Only contract, cases, runner, adapter, tests and documents |

**Approval:** the contract and D-040 record the user's approval of plan 19, for contract and cases only. **I could not verify it.**

## Modernization readiness gate: READY, under these conditions
A developer can build and test the .NET version from this contract without a design question. The gate opens when:
1. My `workflow` runs of 03, 04, 06, 08, 10 and 11 pass on copy c. If one fails, this verdict is void.
2. The release manifest is made and includes `tests/equivalence`.
3. The user approves the building itself (plan 19A). This review does not replace that.

If you correct Q1 or Q2, tell me the new commit before I run. A change of the adapter (Q2) also needs the workflow cases of your suite again; a change of the contract text (Q1) needs only `offline`.

## Round 4

# QA review of plan 19: contract of the independent online bank

**Verdict: PASS WITH FINDINGS (three LOW open; no CRITICAL, HIGH or MEDIUM).**

- **Tested commit:** 828d917.
- **Accepted commit:** 78df8fb (local main). It differs from 828d917 by one line of `modernization/online/CONTRACT.md`, which corrects finding Q1.
- The condition of my previous report is met: I ran the six workflow cases myself on staging copy c, and all passed.
- Paths are relative to the repository root, because the full paths contain the user's name.

## 1. My own runs
All through `scripts/qarun.py`: clean snapshot, confined, source unchanged. The six runs on MVS have the same source checksum (`7bc3c1dc...`).

| Check | Commit | Where | Result | Report |
|---|---|---|---|---|
| workflow 03-business-day | 828d917 | MVS, copy c | PASS, 22/22 steps | `results/qa/828d917-20261230-232209/report.json` |
| workflow 04-retry | 828d917 | MVS, copy c | PASS, 18/18 | `results/qa/828d917-20261230-232349/report.json` |
| workflow 06-month-end | 828d917 | MVS, copy c | PASS, 25/25 | `results/qa/828d917-20261230-232609/report.json` |
| workflow 08-publishing | 828d917 | MVS, copy c | PASS, 18/18 | `results/qa/828d917-20261230-233006/report.json` |
| workflow 10-access-withdrawn | 828d917 | MVS, copy c | PASS, 15/15 | `results/qa/828d917-20261230-233214/report.json` |
| workflow 11-order-of-numbers | 828d917 | MVS, copy c | PASS, 13/13 | `results/qa/828d917-20261230-233321/report.json` |
| offline | 828d917 | Mac | PASS | `results/qa/828d917-20261230-232051/report.json` |
| offline | 78df8fb | Mac | PASS | `results/qa/78df8fb-20261230-232922/report.json` |
| modern csharp-semantic | a4cba28 | Mac | PASS, 19/19 cases | `results/qa/a4cba28-20261230-215229/report.json` |

**Read, not run by me:** the full suite at 828d917, `results/acceptance/20261230-225216/summary.json`: 50 suites, every exit 0. It contains all eleven workflow cases, the `demo` scenario and the six modern batch versions. For cases 01, 02, 05, 07 and 09 at this commit I rely on that suite.

## 2. Balances: my calculation against the BKDUMP reports of my runs
| Case | 1001 | 1002 | 2001 | 3001 | Equal |
|---|---|---|---|---|---|
| 03 | 1500.00 | 25100.50 | -1025.00 | 1000.00 | yes |
| 04 | 1454.00 | 25046.00 | 53.00 | 1000.00 | yes |
| 06, after 20261231 | 1500.00 | 26003.49 | -1026.01 | 1000.00 | yes |
| 06, after 20270131 with restart | 1505.00 | 26007.05 | -1027.02 | 1000.00 | yes |
| 08 | 1490.00 | 25010.00 | 50.00 | 1000.00 | yes |
| 11 | 1500.00 | 25000.00 | -979.00 | 1000.00 | yes |

How I derived the main figures:
- **03, funds and fee:** 2001 has 50.00 + 1000.00 limit = 1050.00. So 1050.01 is rejected with P03 and 1050.00 is posted. With the fee of 25.00 this gives -1025.00.
- **06, December:** 1002 earns 1.712329 + 1.780822 = 3.493151, paid 3.49. 2001 owes 2 x 0.505479 = 1.010958, paid 1.01. Discarded: 0.004109.
- **06, January:** 1002 earns 2 x 1.781061 = 3.562122, paid 3.56. 2001 owes 2 x 0.505978 = 1.011956, paid 1.01.
- **11, order of numbers:** X1 is posted with the fee: -975.00. X2 is rejected, because only 25.00 is available. X3 brings -985.00 with no second fee, and 6.00 comes in: -979.00.

I recalculated every other expected amount, status, reason and order in the eleven cases as well, and found none wrong.

## 3. Return codes and abends in my runs
- Four job results are not RC 0, all of them intended:
  - Case 06: `OBEXTR` refused twice, step CHECK RC 16, before anything was extracted (month end skipped; day already completed).
  - Case 08: `OBEXTR` refused, step EXTRACT RC 16 (day not published yet).
  - Case 08: `OBDONE` stopped on purpose, job 5858, `ABEND S806` in step REFRESH. The next inquiry answered `closed`.
- Every step named NOT EXECUTED in the logs follows from one of these refusals.
- There is no `IKF9xx` message in any job output of the six runs.
- In case 04 two online tasks were also broken on purpose, just before and just after recording. Both requests exist exactly once.

**The suite can fail.** During development case 06 failed on a wrong assumption about MVS, and the adapter crashed on unexpected screens. Both were reported as failures.

## 4. Verdict per acceptance criterion
| Criterion of plan 19 | Verdict |
|---|---|
| Every required capability maps to a .NET use case and to versioned, reviewed expected outcomes | **PASS.** 17 capabilities, 11 cases |
| Fixtures verified against actual KICKS behaviour | **PASS.** Six cases by my runs, all eleven by the suite |
| No unapproved change of business semantics, no omitted feature | **PASS** |
| Existing mainframe demo still passes | **PASS** (`demo` in the suite) |
| All six modern batch versions still pass | **PASS** (suite at 828d917; C# also by my run at a4cba28) |
| No web application built in this plan | **PASS.** Only contract, cases, runner, adapter, tests and documents changed |
| QA approves the reference baseline and the readiness gate | **PASS,** with the conditions in section 6 |

## 5. Findings
**Closed during the review:** 1 HIGH, 9 MEDIUM and the LOW ones not listed below. The most important:
- The rule about refusals contradicted the approved behaviour (HIGH).
- "The same request" was not defined.
- Seven kinds of wrong versions would have passed the first ten cases. New steps and case 11 now detect them.
- The reuse column promised more than the C# code does.
- Steps, test stops and the operator's role were not described.
- The contract said two different things about starting a day from the screen.
- Q1, corrected in 78df8fb: for a supervisor, the history of an unknown account is `none`. This matches `OBHIS.cbl`.

**Open:**

| Id | Severity | Finding | Effect |
|---|---|---|---|
| Q2 | LOW | Beside a refusal the KICKS adapter reads a blank customer as the next caption (`"customer": "TYPE . . . ."`, case 08 step 10) | At worst a false FAIL; no case asserts it |
| Q3 | LOW | Rights remembered in a session are found only if the new version's adapter keeps users signed in during operator steps. MVS cannot show this, because its batch needs the files | The contract makes it a duty of the adapter; check it when the first .NET adapter is reviewed |
| Q4 | LOW | `any_of` in case 08 would also accept the old open view from MVS | Low risk: the stop is now checked by step name, my run answered `closed`, and the `refresh` scenario tests the closed state |

**Not verified by me:** the contract and D-040 record that the user approved plan 19, for contract and cases only. I cannot see that approval.

## 6. Modernization readiness gate
**READY.** The contract is complete and agrees with its cases. The expected answers follow from the rules and are confirmed on real MVS and KICKS. I found no open design question that would stop a developer.

Before building starts:
1. Make the release manifest with `tests/equivalence` and this review, so that the baseline is frozen. The manifest of 6b8d124 does not contain the cases.
2. Get the user's separate approval for plan 19A. This review does not replace it.
3. Update `docs/HANDOFF.md`, which I last saw saying that plan 19 waits for approval.

Staging copy c is free again. It holds the data of case 11.
