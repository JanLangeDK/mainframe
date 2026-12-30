# Operate the online banking pilot yourself

In front of an audience: [PRESENTER.md](PRESENTER.md), 10 steps with the expected amounts.

Needs MVS running (`uv run scripts/status.py`) and your HERC02 password. Test data only. Keys in c3270: Enter; F3
(on a Mac laptop fn+F3); Clear = Ctrl-A then C; leave c3270 = Ctrl-] then `quit`. Commands with `$` are for a second
Mac terminal in the repository folder.

0. Fresh data (deletes earlier pilot requests): `$ uv run scripts/obank.py reset --confirm`
1. Connect: `$ c3270 127.0.0.1:3270`. The logo appears; press Clear if there is no `Logon ===>`.
2. Log in: type `HERC02`, Enter, then the password, Enter. Press Enter at `***`. In the ISPF menu type `X`, Enter, until
   `READY`.
3. Start KICKS and the banking application: type `EXEC 'HERC02.OBANK.CLIST(OBANK)'`, Enter.
4. The menu appears by itself ([screen](screens/1-menu.png)). F3 on the menu ends
   KICKS.
5. Menu: type `1`, Enter.
6. Account: type `0000001001`, Enter. Posted balance 1,500.00 ([screen](screens/2-account-inquiry.png)). F3.
7. Transfer: type `2`, Enter. From `0000001001`, to `0000001002`, amount `100.50`, any text; use Tab only where the cursor
   does not move by itself (account fields skip on when full). Note the request id. Enter
   ([before](screens/3-transfer-request.png), [after](screens/4-transfer-recorded.png)).
8. Pending: F3, `1`, `0000001001`. The balance is still 1,500.00; PENDING OUT shows 100.50
   ([screen](screens/6-pending-shown.png)).
9. Batch. First end KICKS, because the batch waits for the files: F3 to the menu, F3 again, `READY` appears. Then
   `$ uv run scripts/obank.py day 20261202` (about 15 s, every job must be OK).
10. Check: repeat steps 3 to 6. 1001 shows 1,399.50, 1002 shows 25,100.50, the request is POSTED.
11. End: F3, F3, then `LOGOFF`.

Try also: a transfer to `0000003001` (frozen, refused at once, [screen](screens/5-transfer-refused.png)); 5000.00 from
`0000002001` (accepted online, rejected by the next batch day for lack of funds, [screen](screens/7-rejected-by-batch.png)).
Roles: as HERC02 look at `0000003001`: not authorized. HERC01 (supervisor) sees it, and finds HERC02's request with option 3; HERC02 does not find
one of HERC01.
History: menu option 7, account `0000001001`, Enter: posted and rejected requests, newest day first ([screen](screens/8-history.png)); F8 and F7 turn pages. LIST `S`: the statement, there after a
month end (`day 20261231`, [screen](screens/9-statement.png)). LIST `X` (HERC01 only): the exception report.
Batch status (HERC01): menu option 8 before the day, between its jobs and after it ([screen](screens/10-batch-status.png)); option 7, LIST `R`: the reconciliation of the day.
Cash: menu option 5, account `0000001001`, amount `100.00`, Enter; F3; option 6, same account, `25.00`, Enter. The inquiry shows both as pending; after the next
batch day the balance is 75.00 higher.
Customers: menu option 4, type `ANNA`, Enter: her accounts and address. Type `2` at SHOW ACCOUNT OF LINE NO, Enter: the inquiry of `0000001002`; F3 to the
menu. `CARA` is found by HERC01 only.
Use the next date for each batch day (20261203, ...).

## If something goes wrong
| Situation | What to do |
|---|---|
| Connection lost, or no answer after Enter on a transfer | Log on with `HERC02 RECONNECT`. Menu option 3 with the request id: it shows the record, or lets you finish under the same id. Never start a new transfer first |
| `USERID HERC02 IN USE` | The old session still runs: log on with `HERC02 RECONNECT` |
| `ONLINE BANKING IS CLOSED` | The batch has the files: wait, start again |
| `obank.py` stopped with a timeout | The job is still waiting in MVS. End all sessions, wait until it has run, then repeat the command |
| `day` refused after a wrong date | Run `day` with the right date: it takes the transfers over. Only a date that was completed counts |
| BKBKUP refused: `OBDAYCK REFUSED` | The extract or the validated input is not of this day (jobs of two days mixed up). If the message names a completed day, first run `obank.py run OBDONE --date` for it. Then run `day` for the day you want: it extracts and validates again |
| `INPUT AND EXTRACT DIFFER` in the same message | The extract was interrupted. Nothing is lost: run the same `day` again; it takes the same requests once more. If OBEXTR itself abends again with `D37`, TRANIN is full (80 tracks, some thousands of requests): it must be allocated larger first; the requests stay safe meanwhile |
| Batch does not go on | Somebody still has KICKS open: end it with F3 on the menu |
| `obank.py day` failed | Find the cause. Failed before the day was opened (OBEXTR, BKVAL, or BKBKUP refused): run the same `day` again. Failed later: `day DATE --restart` |
| Failed only in OBDONE, or the screens say `CLOSED: BALANCES ARE BEING UPDATED` | `uv run scripts/obank.py run OBDONE --date DATE` (can always be repeated, posts nothing). DATE is the last completed day: `run OBLIST` shows it with the state of the view, and a refusal names it. Until it has finished, no balance, status or new transfer is available, because results and balances may not belong together |
| `IEC161I 056-084`, or `run OBLIST` abends S03B | A job or session ended without closing the files. `uv run scripts/obank.py run OBVERFY` changes no record; then repeat |
| `Transaction Abend Code ...` | Press Clear, type `OBMN`, Enter; check the request id with option 3 |
