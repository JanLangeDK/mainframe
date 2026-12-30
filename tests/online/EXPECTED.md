# Online pilot: expected results, derived by hand

Source: docs/banking/REQUIREMENTS.md (posting rules P01-P03, overdraft fee 25.00 when a current account goes from >= 0 to < 0) and the
test masters in tests/banking/base. Not copied from program output. Posting order = request id order.

Opening balances: 1001 1500.00 (overdraft limit 500), 1002 25000.00 (limit 0), 2001 50.00 (limit 1000), 3001 1000.00
(frozen). Total 27550.00.

## Day 20261202
| Request | From -> to | Amount | Result | 1001 | 1002 | 2001 |
|---|---|---|---|---|---|---|
| R1 normal | 1001 -> 1002 | 100.50 | posted | 1399.50 | 25100.50 | 50.00 |
| R2 abend before the write, then finished | 1001 -> 2001 | 20.00 | posted | 1379.50 | 25100.50 | 70.00 |
| R3 abend after the write | 1002 -> 1001 | 300.25 | posted | 1679.75 | 24800.25 | 70.00 |
| R4 line dropped at submission | 1001 -> 1002 | 40.00 | posted | 1639.75 | 24840.25 | 70.00 |
| R5 too large: 70 - 5000 < -1000 | 2001 -> 1001 | 5000.00 | rejected P03 | 1639.75 | 24840.25 | 70.00 |
| R6 crosses zero: fee 25.00 | 2001 -> 1002 | 120.00 | posted | 1639.75 | 24960.25 | -75.00 |

Total 1639.75 + 24960.25 - 75.00 + 1000.00 = 27525.00 = 27550.00 - 25.00 fee.

## Day 20261203 (interrupted after BKPOST, restarted)
R7 1002 -> 2001 75.00 posted once: 1002 24885.25, 2001 0.00. R8 (1001 -> 1002 10.00) is submitted during the interruption
and stays pending: 1001 stays 1639.75. Total 27525.00.

## Day 20261204
R8 posted: 1001 1629.75, 1002 24895.25. Total 27525.00.

## Concurrent submission (own data, day 20261202)
Two sessions, five transfers each, 1002 -> 1001: session A 1.01 to 1.05 (sum 5.15), session B 2.01 to 2.05 (sum 10.15);
then both sessions submit one request id with the same content (3.00). The same again (4.00), one task
held by the debugger just before its WRITE while the other submits. Twelve records, 22.30 moved:
1001 1522.30, 1002 24977.70. Total 27550.00.

## Guards (own data)
Two transfers 1001 -> 1002, 10.00 on 20261202 and 20.00 on 20261203, each posted once whatever extra or mistaken jobs
run in between: 1001 1470.00, 1002 25030.00. Total 27550.00.
Then the jobs of two days are mixed up (QA N1, N2). 40.00 is extracted for 20261205, then again for 20261206; only 20261206
may post it: 1001 1430.00, 1002 25070.00. 50.00 is extracted for 20261208, then with a new 60.00 for the earlier 20261207;
20261207 posts both: 1001 1320.00, 1002 25180.00.
Last, 70.00 is extracted for 20261209 but the batch jobs are run for 20261210 (QA R3-1); day 20261211 posts it:
1001 1250.00, 1002 25250.00.

## Interrupted extract (own data, plan 07)
10.00 and 20.00, both 1001 -> 1002, taken by 20261202. The extract stops with a JCL error (nothing changed: both P) and with an abend for lack
of space for its output, which here is a scratch dataset (both E; TRANIN stays empty). Genuine MVS failures, both. Then simulated leftovers in TRANIN (tests/online/extract.json): second
card missing, first missing, a card of an older extract, a card twice, another amount, a blank card before another one. Each passes BKVAL (a reject is no failure) and BKBKUP is refused,
naming the first id that differs.
The extract is repeated; the day posts each once: 1001 1500.00 - 30.00 = 1470.00, 1002 25030.00. Day 20261203 posts nothing more.

## Interrupted refresh (own data, plan 08)
10.00 from 1001 to 1002 (posted) and 9000.00 from 2001 to 1002 (rejected P03: 2001 has 50.00), day 20261202. After BKCOMIT and before OBDONE the old
view is still consistent: 1001 1500.00, request in batch. OBDONE is then stopped at nine places (tests/online/refresh.json; with a customer copy made incomplete before it, VIEW refuses with RC 16): inside OBSTAT after the posted request (its
second input has the wrong record length), before the refresh, during it (one account copied), with an incomplete refresh that ends RC 0, and
before the view is opened. Each time menu, inquiry and transfer say CLOSED and show no amount and no status, and no extract for the next day is
possible. OBDONE is repeated twice: 1001 1490.00, 1002 25010.00, 2001 50.00, 3001 1000.00 (total 27550.00), both users see them with the
business day. Day 20261203 changes nothing.

## Roles (plan 10, own data, scenario access, D-033)
- P01: teller sees 2001 (50.00), not 3001; supervisor sees 3001 (1,000.00). P02: teller transfers 10.00 from 1001 to 1002, supervisor 20.00 from 1002
  to 1001; from 3001: not active. P03: neither the other user's recorded request nor an unused number is shown to the teller; inquiry of 1001 shows
  PENDING IN 20.00, but no line for it. P04: supervisor records 30.00 (1001 to 1002) under the teller's number; it stays the teller's.
- P05: a user who is not in the list gets no data, by menu or by typing the transaction. Day 20261202: 1001 1500 - 10 + 20 - 30 = 1480.00,
  1002 25020.00.

## Customer search (plan 12, own data, scenario customer, D-035)
- Searches, refusals and selections: tests/online/customers.json. The menu follows each time.
- A transfer of 10.00 from 1001 is PENDING OUT in the inquiry opened from the search. Day 20261202: 1001 1490.00, 1002 25010.00.
- 1,000 accounts, the customer changing at every one (customers.json, "many"): the slowest case for both roles, each search below 2.5 s. A teller waits as long for
  a hidden customer as for one that does not exist.
- With 1,001 accounts a search that must read all is refused and lists nothing; the supervisor's for ANNA is full after ten lines and answers as before.

## Many requests and the archive (plan 11, own data, staging only: tests/online/volume.py, D-034)
- Day 20261202: 10.00 (teller) and 20.00 (supervisor) from 1001 to 1002 posted, 9000.00 from 2001 (balance 50.00) rejected, two numbers not used. Then
  3,000, 12,000 and 19,900 finished requests of 20261201: totals are shown. 30,000 and 60,000: no totals, no list. Each inquiry below 2.5 s.
- Day 20261203 posts 30.00. The archive job is refused while the day is in progress and before OBDONE. Then 40.00 is recorded and one number issued.
- Stopped before the archive is written, before the new PENDING is complete and before the pause: PENDING is unchanged. Then one of the two old numbers, already
  copied to the archive as unused, is used for 60.00.
- What stays (tests/online/archive.json): the 30.00, the 40.00, the 60.00 and the fresh number. The other 60,004 leave.
- The fresh number is used for 50.00. With three requests IN BATCH the archive job leaves them. Day 20261204: 1001 1500 - 10 - 20 - 30 - 40 - 50 - 60 = 1290.00,
  1002 25210.00. The next archive job moves the 30.00, the one after day 20261205 the other three: 60,008 in the archive, the 60.00 as posted.
- Control record lost: the next number is 5000060001, after the highest archived one.

## Deposits and withdrawals (plan 13, own data: tests/online/cash.json)
- 1001 starts with 1500.00: deposit 100.00, withdrawal 25.00. Before the batch the balance is 1500.00, pending in 100.00, pending out 25.00; after day 20261202,
  restarted after BKPOST, 1575.00.
- 2001 has 50.00 and a limit of 1000.00: a withdrawal of 1050.01 is recorded, then rejected with P03 (one cent too much). Then the supervisor takes out
  1050.00 under the teller's number: posted, because the fee of 25.00 is not part of the test for funds: 50 - 1050 - 25 = -1025.00. His own deposit of 7.00 to 1002.
- 1002: a withdrawal of 10.00 broken before the write is not there and is finished under its number; a deposit of 5.00 broken after it is there. 25000 - 10 + 5 + 7 = 25002.00.
- One transfer of 1.00 from 1002 to 1001 without a type: the extract refuses, two more in the archive. OBTYPE is stopped after the archive: the extract
  still refuses. Repeated it changes 0 and 1, then 0 and 0; day 20261203: 1001 1576.00, 1002 25001.00.

## History and statements (plan 14, own data: tests/online/history.json)
- Day 20261202: 100.50 from 1001 to 1002; 1050.01 (teller) and 9000.00 (supervisor) from 2001 rejected with P03. Day 20261203: 20 transfers of 1.00 from 1002 to 1001.
- 1001 then has 21 movements: 15 on page 1, 6 on page 2, the oldest -100.50 with balance 1399.50, the newest with balance 1419.50.
- Month end 20261231: interest of 1002 is 25100.50 x 0.025 / 365 + 2 x (25080.50 x 0.025 / 365) = 5.154896, paid as 5.15; balance 25085.65.
- 2001: the teller sees the 1050.01 only, the supervisor both. Statements and exceptions equal the printed reports of BKSTM and BKEXC line by line, and every posted line
  of the history is a line of the statement.
- The larger file (OBRPTX) holds the same lines, also when it was stopped before the new name and finished with OBRPTR.

## Batch status (plan 15, own data: tests/online/status.json)
- 10.00 from 1001 to 1002 on day 20261202; posting stops with S806 after the check step, a commit is refused, the restart completes: 1001 1490.00, 1002 25010.00.
- Day 20261203 has no requests; it is looked at before the commit, after it, with OBDONE stopped before VIEW, and published. Balances stay the same.
- Month end 20261231: looked at after the backup, after posting, with interest and then the restore stopped (S806), after the statements, and published.
  Interest of 1002, once although it was stopped and repeated: 3 days x (25010.00 x 0.025 / 365) = 5.139, so 5.14; balance 25015.14.
- The day after it is the month end 20270131: both statements can be read, the newest first. Interest 25015.14 x 0.025 / 365 = 1.7134, so 1.71; balance 25016.85.

## Serious failures (plan 09, own data each, staging only: tests/online/recovery.py)
- Cancel: 10.00 (cancelled just before the write: not there, finished with option 3) and 20.00 (just after it: there). Day 20261202 posts both:
  1001 1470.00, 1002 25030.00.
- Crash after the write of 10.00: there or not, exactly one after option 3; 1001 1490.00, 1002 25010.00.
- Crash after ten confirmed transfers of 1.00 to 10.00: all older than 15 s are there; lost ones are the latest without a gap; entered again,
  each amount exists once.
- Crash as soon as MVS has BKPOST, with one transfer of 10.00: restart posts it once; 1001 1490.00, 1002 25010.00, also after the next day.
- PENDING full (n requests of 1.00 from 1002 to 1001 fill it): no number is issued; after OBPENDX a transfer of 10.00 from 1001
  is recorded. All requests
  survive OBPENDX stopped while copying and before the rename. Day 20261202: 1001
  1500.00 + n - 10.00.
- Control record removed: nothing shown or taken; after OBRECTL and OBDONE a second transfer of 10.00, equal to the
  first, gets number 2. Both posted on their days: 1001 1480.00.
- Crash right after a completed day with 10.00: posted once, whatever was left of the day; 1001 1490.00, also after the next day.
- Crash during the pause of the archive job and right after its end, with 10.00 of the day before and 20.00 of the last day: both are always in PENDING or in the archive; in
  the end the 10.00 is archived only, the 20.00 current. 1001 1470.00, 1002 25030.00.
- Completed day with 10.00 examined as after a crash: refused as a restart and as a new day; BKREC RC 0, HIST(0) shows the day, OBDONE RC 0.
  With the master record of 1001 set back to its backup (as if that update had been lost, 1500.00): BKREC RC 8.
