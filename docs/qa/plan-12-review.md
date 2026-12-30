# QA review: plan 12, customer search

Reports of the independent reviewer, unchanged except for paths of temporary folders.

## Round 1

**Verdict: PASS WITH FINDINGS** (no HIGH). Reviewed 5e10e83. Execution evidence is from p12-tested (8ccde87); I confirmed the difference is plan 11 files only.

**Open, not a finding:** full acceptance suite on 5e10e83. I started no MVS job, so I did not run `regress.py`.

**Criteria**
- **Find, view, select, reject: holds.** 107/107 checks in `o12b-c.log`. I derived the values in `customers.json` from `tests/banking/base` and `access.txt`; they agree. The day balances also agree: 1001 = 1500 - 10 = 1490.00, 1002 = 25010.00.
- **Compiled and executed: holds.** OBCUS, OBINQ, OBMENU and OBSCUS built with max RC 4. OBCUS has only IKF4072I and one IKF5011I (card 739, `MOVE WS-FOUND TO NL-NO`, bounded by 10), both justified. In OBDONE job 1582, REPRO copied 4 accounts and 3 customers.
- **Balances and transfers unchanged: holds for what was run** (`customer`, `refresh`). `main`, `access` and the other scenarios are part of the open suite.
- **Teller isolation: holds for content and messages.** A hidden customer and a non-existent one take the same path and get the same text. OBINQ asks OBAUTH again. Timing is finding 1.
- **OBDONE unfinished: holds.** Search was refused at all five stops and at a repeated stop.

**Findings**
1. **MEDIUM: response time depends on hidden accounts.** `OBCUS.cbl` LOOK-AT-ONE/CHECK-ACCOUNT calls OBAUTH only for accounts whose customer fits.
   - With 1,000 accounts, 998 fitting took 1.77 s; one fitting took 0.42 s. That is about 1.35 ms per fitting account.
   - Scenario: a teller compares `CARA` with a nonsense name. A hidden customer with hundreds of accounts is visibly slower; one with few accounts would need many repeated measurements. This is inferred from those two runs; I did not measure a hidden customer.
   - D-035 says without qualification that the search "does not tell who is a customer". Fix it or state the limit.
2. **MEDIUM: an incomplete customer copy can be opened.** `OBVIEW.cbl` compares only ACCTMAST with ACCTONL.
   - Scenario: the CUSTONL REPRO ends RC 0 but is incomplete, the case plan 08 tests for accounts. The view opens with old or missing customers.
   - `REPLACE` also never removes a customer deleted from the master.
   - Plan scope item 3 asks for the plan 08 mechanism, failing closed. The OBDONE.jcl header ("opens it when the copy equals the master") is not true for customers. No refresh stop touches CUSTONL.
3. **MEDIUM: the 1,000-account limit was not timed in its worst case.** `onlinetest.py` `accounts_loaded` gives 998 accounts to one customer, so READ-CUSTOMER runs about three times.
   - Scenario: 1,000 accounts whose customer changes at every account add about 1,000 keyed reads. If one costs about as much as an OBAUTH call, a prefix that fits them all takes roughly 3 s. That is above the 2.5 s target and nearer the 5 s KICKS limit. This is an estimate.
4. **LOW: one account without a customer record disables search for everyone.** READ-CUSTOMER sets `X` on NOTFND, and `BKLOAD.cbl` does not check that the customer exists. Every search that reaches the account says "NOT AVAILABLE NOW. TRY AGAIN.", permanently.
5. **LOW: the limit rule is ambiguous.** `customers.json` says "more accounts than may be searched ... nothing". By the code, a supervisor searching `ANNA` with 1,001 accounts gets ten lines and THERE ARE MORE. `EXPECTED.md` describes this only for 1,000, and it is untested for 1,001.
6. **LOW: an invalid line number removes the list.** `X`, `0`, or a blank followed by `1` gives "TYPE A NUMBER FROM THE LIST" with no list shown (READ-SEARCH). The list itself prints ` 1` with that blank. Line `3` of 2 keeps the list.
7. **LOW: test gaps.**
   - No search returns two customers, so `WS-ONE-CUST = 'N'` never runs.
   - Exactly ten matches, and selecting line 10 or 11.
   - EXITED and CLOSED status.
   - OBCU typed directly by a user without rights; `user_without_rights` covers only OBIN and OBXF.
   - The C01 to C03 screens are not saved, only matched strings in `results.json`.
8. **LOW: demo screenshots not updated.** Scope item 4 asks for it. `docs/online/screens/1-menu.png` predates option 4, and there is no customer search screen.

**Can the tests fail?** Yes, by reasoning; I ran no mutation. Without the OBAUTH check, `CARA` as teller would show FICTIONAL. Without CHECK-VIEW, the V01 search checks would lack CLOSED. A changed limit breaks the 1,000/1,001 pair.

**Offline checks:** 149 unit tests OK; `analyse.py --check` up to date; `banktest.py --impl csharp-semantic` 19/19, goldens match.

**.NET-readiness gate: content passes, record open**
- **Rules and roles:** search rules added (D-035); D-033 unchanged.
- **Contract:** fields, messages and use cases are in `customers.json`, replayable without screenshots. Resolve finding 5 first, or .NET inherits an ambiguous rule. Do not carry finding 1 over as required behaviour.
- **Batch contract:** no batch program or batch copybook changed; C# compatible. I did not run the other equivalents.
- **Blocker for closing the gate:** the gate record (handoff or acceptance record, evidence identity on the final commit) does not exist yet.

## Round 2

**Verdict: PASS WITH FINDINGS, not yet acceptable.** Finding 2 is unproven, and the planned repeat will fail. Reviewed e7da744; the MVS run carries that commit.

**Your explanation of the five failures is correct.** Job 3690 left one customer in CUSTONL. Job 3694 ("during the refresh") then copied all 3. In job 3698, `COUNT(1)` with REPLACE rewrote one record of a complete copy, so VIEW rightly ended RC 0. The later failures follow from the open view.

**New finding 9, MEDIUM: the planned reorder moves the fault to the accounts.**
- With "customers incomplete" before "during the refresh", its OBDONE copies all 4 accounts.
- "Refresh incomplete but RC 0" then rewrites one record of a complete ACCTONL, and CUSTONL is complete too. VIEW will end RC 0 instead of 16.
- Plan 14's `refresh.json` has the same order. I found no finished run of it.
- Fix: keep the present order and run the one-customer OBCUSIN immediately before the customers stop.
- The running suite has the unfixed order, so expect its `refresh` to fail.

**Round 1 findings**
1. **Timing: closed.** OBCUS asks OBAUTH for every account before reading its customer. Teller searches took 1.79 to 1.83 s whatever the text (hidden 1.80, none 1.83).
2. **Customer copy: open.** The OBVIEW comparison reads correctly and accepts equal copies (jobs 3656, 3725). Its refusal has never been executed.
3. **Worst case: closed.** The customer changes at almost every account (495/494 alternating). Slowest: teller 1.83 s, supervisor 0.51 s.
4. **Missing customer record: closed.** Customer 00000009 shows NO RECORD; other searches work.
5. **Limit rule: closed.** The wording matches the code, and the supervisor's `ANNA` with 1,001 accounts is tested.
6. **Line number: closed.** `X` keeps the list; blank plus `2` opens 0000001002.
7. **Test gaps: closed.** Two customers, exactly ten matches, lines 10 and 11, EXITED, CLOSED and OBCU typed directly all pass. Screens are saved.
8. **Screenshots: open (LOW)**, deferred to plan 16.

**New finding 10, LOW: the timing check cannot detect the old leak.** `many_accounts` allows 0.5 s, but hidden CARA has only ten accounts. At about 1.35 ms each, the old code would differ by about 14 ms and pass. Give the hidden customer several hundred accounts, or also compare with a search that fits the teller's own accounts.

**e7da744:** the parser change is sound. Only a time-stamped `$HASP395` line before the job statistics counts, and a unit test covers a quoted log.

**Open:** full suite. So far `acc12.log` shows 9 entries, all PASS, including the unit tests and all six modern implementations; no online scenario yet.

**.NET-readiness gate: not closed**
- **Contract:** `customers.json` is now unambiguous and replayable, including limits and missing records.
- **Batch:** contract unchanged; all six modern implementations pass.
- **Blockers:** a passing `refresh` that shows the finding 2 refusal, the full suite, and the gate record on the final commit.
