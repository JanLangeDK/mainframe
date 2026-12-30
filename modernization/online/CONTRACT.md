# Contract of the independent online bank (v1)

What a new version of the online bank must do to count as equal to the one on MVS. It describes behaviour, not screens and not technology. Written in plan 19
(approved by the user on 2026-12-30: contract and test cases only); the .NET version was approved on 2026-12-31 (plan 19A and later): [README.md](README.md).

**Baseline:** commit `6b8d124`, release manifest [2026-12-30.json](../../docs/releases/2026-12-30.json) (checksums of the fixtures, suites and reviews of plans 01–18).
**Rules:** `BR-…` in [REQUIREMENTS.md](../../docs/banking/REQUIREMENTS.md), `D-…` in [DECISIONS.md](../../docs/DECISIONS.md), status and freshness in
[STATUS.md](../../docs/online/STATUS.md). **Batch:** [batch contract](../banking/CONTRACT.md), already met by six versions.
**Test cases:** [tests/equivalence/v1](../../tests/equivalence/v1), played by `uv run scripts/equivalence.py`. Expected answers are derived by hand from the rules
(`by_hand` in every case), then confirmed on real MVS and KICKS through 3270 screens and batch jobs.

## Capabilities
Every row must be present in the new version. "Reuse" names the rule in `modernization/banking/csharp/semantic` that is already proven equal for the batch part of the row;
"new" means there is none. C04 is new although `Rules.ValidationReason` exists: its answers for the daily file (V04, V05, V06) are coarser than those a user gets.

| Id | Capability | Rules | Legacy source | Use case | Reuse | Cases |
|---|---|---|---|---|---|---|
| C01 | Roles: teller, supervisor, nobody else | D-033 | OBAUTH, OBMENU | Authorize | new | 01, 02, 03, 04, 10 |
| C02 | Customer search and detail | D-035 | OBCUS | FindCustomer | new | 01, 10 |
| C03 | Account inquiry with day, pending totals, latest requests | D-030, D-031, D-034 | OBINQ | ShowAccount | new | 01, 03, 07, 08, 09, 11 |
| C04 | Deposit, withdrawal, transfer request | BR-V05, BR-V06, D-036 | OBXFR | SubmitRequest | new | 02, 03, 05, 11 |
| C05 | Request status: not recorded, pending, in batch, posted, rejected | D-030, D-031 | OBXFR, OBSTAT | FindRequest | new | 03, 04, 06, 07, 08 |
| C06 | Retry under the same number, supervisor finishes a teller's number | D-033, D-036 | OBXFR | SubmitRequest | new | 04, 05 |
| C07 | Posting, funds, fee, rejection | BR-P01, BR-P02, BR-P03, BR-P04, BR-P05, BR-P06 | BKPOST, BKPFEE | RunBusinessDay | Posting.Post, Rules.PostingReason, Rules.OverdraftFee | 03, 05, 11 |
| C08 | Interest | BR-I01, BR-I02, BR-I03 | BKINT | RunBusinessDay | Rules.DailyAccrual, Rules.ApplyInterest | 06 |
| C09 | History | D-037 | OBHIS, OBPUB | ShowHistory | new | 01, 03, 06, 07, 08, 09, 11 |
| C10 | Statements | BR-S01, BR-S02, D-037 | BKSTM, OBHIS | ShowStatement | Statements.Run | 01, 06 |
| C11 | Exceptions of a day | BR-E01, D-037 | BKEXC, OBHIS | ShowExceptions | EndOfDay.Exceptions | 01, 03 |
| C12 | Reconciliation of a day | BR-R01, BR-R02, BR-R03, BR-R04, BR-R05, BR-R06, D-038 | BKREC, OBHIS | ShowReconciliation | EndOfDay.Reconcile, Detail.Check | 01, 03, 06 |
| C13 | Business day: order, dates, no skipped month end | BR-O01, BR-O02, BR-O05, BR-O06, BR-O07 | BKORULE, BKCTL, OBEXTR | RunBusinessDay | Rules.OperationsRefusal, Rules.BusinessDate | 06, 07, 08 |
| C14 | Batch status | D-038 | OBOPS | ShowBatchStatus | new | 01, 03, 06, 07, 08 |
| C15 | Restart after a stop | BR-O03, BR-O04 | BKREST, BKORULE | RestartBusinessDay | Jobs.All | 06, 07 |
| C16 | Publishing a completed day | D-031 | OBDONE, OBVIEW | PublishDay | new | 08 |
| C17 | Old requests: current list, search by number for ever, expiry | D-034 | OBARCH, OBXFR | FindRequest, ArchiveRequests | new | 09 |

Not in the contract, because the bank on MVS does not have it: opening accounts, changing customers, user administration, currencies, standing orders.

## How a case is read
A case starts from [the base data](../../tests/banking/base) with no business day done. Each step has who acts (`as`), what (`do`), the input and `expect`.
Everything named in `expect` must be in the answer, lists in full and in order; an answer may contain more. `null`: must be absent. `any_of`: one of these.
Outcomes are words (`recorded`, `account_not_found`), never message texts: a new version chooses its own wording and maps it.

- **Numbers of requests** differ between versions. A case gives each a name (`R1`); only equal and different count. They are unique, never reused and visible to the user.
- **Money** is exact decimal text with two places, interest remainders with six. No tolerance and no binary floating point.
- **Time, terminal, layout, paging** are not compared.
- MVS and a new version are tested against the same `expect`. Where both of two answers are right, `any_of` names them.

## Steps
| Who | Step | Meaning | Outcomes |
|---|---|---|---|
| user | find_customer | search by the beginning of the name or by a number of exactly eight digits; the detail (with address) only when one customer fits | found, no_customer |
| user | inquiry | one account, with all requests counted as pending and at most five listed: the highest numbers, lowest first | shown, account_not_authorized, account_not_found, closed |
| user | issue | ask for a new request and leave: a number is reserved, nothing is recorded | issued |
| user | submit | ask for a new request and send it. `interrupt`: the connection breaks just before or just after recording, the user gets no answer | recorded, one refusal of case 02, no_answer |
| user | finish | open a number that exists and, if it is still unused, send the request under it | recorded; found when it is used already; one refusal of case 02; expired, belongs_to_another_user |
| user | find | open a number | found, not_recorded, expired, never_issued, belongs_to_another_user |
| both | same_number | teller and supervisor have the same unused number open, and both send. `together`: at the same moment, so the two answers come sorted | recorded, already_recorded, number_used_for_another_request |
| both | together | both send their lists of requests at the same moment | counts |
| user | history, statement | from the newest, or from the given `day` or `month`, back; `statement` answers the first one | shown, none (also for an account that does not exist, to a supervisor), account_not_authorized |
| supervisor | exceptions, reconciliation, status | report of one day; state of the batch | shown, none; supervisor_only for a teller |
| operator | day, restart | a whole business day with publishing; go on after a stop | completed, refused with a reason, stopped |
| operator | publish, archive, access | publish the completed day; move old requests; replace the access list | completed, refused, stopped |
| operator | balances | every account, read past the application | - |

Any step of a user may answer `no_access` (not on the access list) or `closed` (balances are being updated). A refused day or restart gives its reason: `not_after_last_completed`,
`month_end_skipped`, `day_in_progress`, `not_the_day_in_progress`, `not_published`; a refused archiving `day_in_progress` or `not_published`. A day in progress has a **stage**: `opened`, `posted`,
`interest_stopped`, `ready_to_close`. **Text** of a request is kept and shown. **Marks** of the day in progress: reconciled, exceptions, statements.

**Stops a new version must be able to make in a test:** `after_posting`, `during_interest`, `before_closing`, `before_publishing` (day), `halfway` (publish), and `before_recording`,
`after_recording` (submit). A test switch for them must not be reachable by users.

**Adapters** report everything they receive, also beside a refusal, so that a leak becomes a failure. They keep users signed in during operator steps where the version allows it
(MVS does not: its batch needs the files), so that remembered rights are found out.

## What must hold
1. **Recorded once.** One number holds at most one request. The same request (type, accounts, amount and text) sent again answers `already_recorded`, another one
   `number_used_for_another_request`; neither is recorded. Opening a used number shows its request. After a lost answer the number tells whether it was recorded.
2. **No mixture.** A posted status, the history and the balance with it appear together, with the business day they belong to (guarantees 1–4 of STATUS.md).
3. **All or nothing.** A transfer moves both sides or neither. A stopped day shows nothing as done, and after the restart every result equals that of a day without a stop.
4. **Rights at every step,** also at submission, from the identity of the sign-in, never from input. What a refusal tells a teller:
   - Search, inquiry, history, statement, the account of a deposit or withdrawal and the from-account of a transfer: the same answer for "not yours" and "does not exist", and no data.
   - The to-account of a transfer may be anyone's, so the teller learns that it does not exist or is not active.
   - A number of another user: that it belongs to another user, and nothing of the request. A number never issued: that.
5. **Funds are decided on the business day,** in the order of the numbers, not at submission and not in the order of recording.
6. **A refused business day changes nothing.** Pending requests stay pending.
7. **History:** newest day first, within a day in the order of the numbers; posted movements for everyone who may see the account; a rejected request at its place,
   for its owner and a supervisor only.
8. **Reads change nothing.** Asking for a new request reserves a number and nothing more.

## Operator
On MVS the operator is not a user of the online bank but the person at the computer who runs commands. That stays: C13, C15, C16, C17 and the access list are commands of the new version on
the same computer, outside the roles of C01 (MVS cannot start a day from the screen at all, D-038). Buttons for them in the browser would be a new right and need the user's decision.

## Intentional difference
Only one; everything else in the cases is the same on both sides.

| Difference | On MVS | In a new version | Case |
|---|---|---|---|
| Closed while publishing | nothing is shown until publishing is finished | may publish in one transaction; the old day stays completely visible until then | 08 |

Completing a day and publishing it stay two steps: a completed day that is not published is a state of its own, the next day is refused then, and publishing can be repeated.

## Limits of MVS, not to copy
Texts cut to 20 characters in lists; 60 pages of history; 20,000 requests per inquiry; 1,000 accounts per search; archiving in a separate file and only without users;
batch status read once per session; a request may be found in two files; protection against a power failure (D-032) is missing.
The rules behind them do apply: what is current, no partial totals, expiry of unused numbers.

## Independence
The user interface is a browser (plan 20 builds the first part). A new version runs without MVS, JES2, KICKS, Hercules or s3270, with its own synthetic data in files, for one computer (loopback only). The choice of a database, a
container or a cloud service is not made here. It reuses the C# rules above as a library or through the batch contract and does not write them a second time.

## Accepting a new version
1. An adapter in `scripts/equivalence.py` (`IMPLEMENTATIONS`) with `reset`, `perform`, `close`; all cases pass against `expect`.
2. The batch cases still pass (`scripts/banktest.py --impl`), for every version.
3. Independent QA. A change of an expected answer needs a rule or a decision as its reason, and a new directory `v2` when its meaning changes.
