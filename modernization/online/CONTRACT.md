# Contract of the independent online bank (v1)

What a new version of the online bank must do to count as equal to the one on MVS. It describes behaviour, not screens and not technology. Written in plan 19;
building anything needs a separate approval (plan 19A and later).

**Baseline:** commit `6b8d124`, release manifest [2026-12-30.json](../../docs/releases/2026-12-30.json) (checksums of the fixtures, suites and reviews of plans 01–18).
**Rules:** `BR-…` in [REQUIREMENTS.md](../../docs/banking/REQUIREMENTS.md), `D-…` in [DECISIONS.md](../../docs/DECISIONS.md), status and freshness in
[STATUS.md](../../docs/online/STATUS.md). **Batch:** [batch contract](../banking/CONTRACT.md), already met by six versions.
**Test cases:** [tests/equivalence/v1](../../tests/equivalence/v1), played by `uv run scripts/equivalence.py`. Expected answers are derived by hand from the rules
(`by_hand` in every case), then confirmed on real MVS and KICKS through 3270 screens and batch jobs.

## Capabilities
Every row must be present in the new version. "Reuse" is code in `modernization/banking/csharp/semantic` that already gives identical results.

| Id | Capability | Rules | Legacy source | Use case | Reuse | Cases |
|---|---|---|---|---|---|---|
| C01 | Roles: teller, supervisor, nobody else | D-033 | OBAUTH, OBMENU | Authorize | new | 01, 02, 03, 04, 10 |
| C02 | Customer search and detail | D-035 | OBCUS | FindCustomer | new | 01, 10 |
| C03 | Account inquiry with day, pending totals, latest requests | D-030, D-031, D-034 | OBINQ | ShowAccount | Rules.Available | 01, 03, 07, 08, 09 |
| C04 | Deposit, withdrawal, transfer request | BR-V05, BR-V06, D-036 | OBXFR | SubmitRequest | Rules.ValidationReason | 02, 03, 05 |
| C05 | Request status: not recorded, pending, in batch, posted, rejected | D-030, D-031 | OBXFR, OBSTAT | FindRequest | new | 03, 04, 06, 07, 08 |
| C06 | Retry under the same number, supervisor finishes a teller's number | D-033, D-036 | OBXFR | SubmitRequest | new | 04, 05 |
| C07 | Posting, funds, fee, rejection | BR-P01, BR-P02, BR-P03, BR-P04, BR-P05, BR-P06 | BKPOST, BKPFEE | RunBusinessDay | Rules.PostingReason, Rules.OverdraftFee | 03, 05 |
| C08 | Interest | BR-I01, BR-I02, BR-I03 | BKINT | RunBusinessDay | Rules.DailyAccrual, Rules.ApplyInterest | 06 |
| C09 | History | D-037 | OBHIS, OBPUB | ShowHistory | Listings.History | 01, 03, 06, 07, 08, 09 |
| C10 | Statements | BR-S01, BR-S02, D-037 | BKSTM, OBHIS | ShowStatement | Statements.Run | 01, 06 |
| C11 | Exceptions of a day | BR-E01, D-037 | BKEXC, OBHIS | ShowExceptions | EndOfDay.Exceptions | 01, 03 |
| C12 | Reconciliation of a day | BR-R01, BR-R02, BR-R03, BR-R04, BR-R05, BR-R06, D-038 | BKREC, OBHIS | ShowReconciliation | EndOfDay.Reconcile, Detail.Check | 01, 03, 06 |
| C13 | Business day: order, dates, no skipped month end | BR-O01, BR-O02, BR-O05, BR-O06, BR-O07 | BKORULE, BKCTL, OBEXTR | RunBusinessDay | Rules.OperationsRefusal, Rules.BusinessDate | 06, 07, 08 |
| C14 | Batch status | D-038 | OBOPS | ShowBatchStatus | new | 01, 03, 07, 08 |
| C15 | Restart after a stop | BR-O03, BR-O04 | BKREST, BKORULE | RestartBusinessDay | Jobs.Restart | 07 |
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

## What must hold
1. **Recorded once.** One number holds at most one request. The same request again answers "already recorded"; another request under it is refused.
   After a lost answer the number tells whether it was recorded.
2. **No mixture.** A posted status and the balance with it appear together, with the business day they belong to (guarantees 1–4 of STATUS.md).
3. **All or nothing.** A transfer moves both sides or neither. A stopped day shows nothing as done, and after the restart every result equals that of a day without a stop.
4. **Rights at every step,** from the identity of the sign-in, never from input. A refusal does not reveal whether an account, customer or request of others exists.
5. **Funds are decided on the business day,** in the order of the numbers, not at submission.
6. **A refused business day changes nothing.** Pending requests stay pending.
7. **History:** newest day first, within a day in the order of the numbers; a rejected request at its place, for its owner and a supervisor only.
8. **Reads change nothing.** Asking for a new request reserves a number and nothing more.

## Intentional difference
Only one; everything else in the cases is the same on both sides.

| Difference | On MVS | In a new version | Case |
|---|---|---|---|
| Closed while publishing | nothing is shown until publishing is finished | may publish in one transaction; the old day stays visible until then | 08 |

## Limits of MVS, not to copy
Texts cut to 20 or 24 characters; 60 pages of history; 20,000 requests per inquiry; 1,000 accounts per search; archiving in a separate file and only without users;
batch status read once per session; no start of a day from the screen; a request may be found in two files; protection against a power failure (D-032) is missing.
The rules behind them do apply: what is current, no partial totals, expiry of unused numbers.

## Independence
A new version runs without MVS, JES2, KICKS, Hercules or s3270, with its own synthetic data in files, for one computer (loopback only). The choice of a database, a
container or a cloud service is not made here. It reuses the C# rules above as a library or through the batch contract and does not write them a second time.

## Accepting a new version
1. An adapter in `scripts/equivalence.py` (`IMPLEMENTATIONS`) with `reset`, `perform`, `close`; all cases pass against `expect`.
2. The batch cases still pass (`scripts/banktest.py --impl`), for every version.
3. Independent QA. A change of an expected answer needs a rule or a decision as its reason, and a new directory `v2` when its meaning changes.
