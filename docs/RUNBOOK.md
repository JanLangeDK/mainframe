# Runbook

Paths (under `~/mainframe/tk5/mvs-tk5`): PRINTER1 `prt/prt00e.txt` (class A) · PRINTER2 `prt/prt00f.txt` (class Z) ·
MVS hardcopy `log/hardcopy.log` · Hercules log `log/hercules.log` (previous run: `hercules.prev.log`) · backups `~/mainframe/backups/`.

## Status
`uv run scripts/status.py` — process, tmux console channel, ports, listener audit (exit 2 if anything is not on
127.0.0.1), `D A,L`. Queries: `uv run scripts/console.py "/d ts,l"`, `"/$DU,PRT1"`, `"devlist 00C"`,
`"facility query HERC_TCPIP_EXTENSION"`. Anything else needs `--force` and human approval.

## Start / IPL  (approval)  — verified 2026-12-29 (96 s, twice)
`uv run scripts/ipl.py` → tmux session `mvs` running native `/opt/homebrew/bin/hercules -f conf/tk5.cnf -o log/hercules.log`
with `local_conf/tk5.parm` sourced and `HERCULES_RC=scripts/ipl.rc` (same as `mvs_arm64`). Waits for
`system initialization complete`. Panel: `tmux attach -t mvs`, detach with Ctrl-b d (never `quit`).
If MVS is started some other way (e.g. `./mvs_arm64` in a terminal) the hardening still applies, but the scripts have no
console channel: status/shutdown report "console unavailable".

## TSO session that hangs in KICKS (seen once, staging copy a, 2027-01-02; cause unknown)
Signs: a key never returns, then `IKJ56425I LOGON REJECTED, USERID HERC02 IN USE` at every logon; one hung session fails all later tests on that copy.
Log on with `HERC02 RECONNECT` and the password, press PA1 (attention) at the message `RECONNECT SUCCESSFUL`, then `LOGOFF` at READY. `Clear` did not help. `/d ts,l` shows whether the user is gone. No operator command needed.

## Graceful shutdown  (approval)  — verified twice (103 s via HTTP before hardening, 133 s via tmux after)
`uv run scripts/shutdown.py --confirm` (refuses while TSO users are logged on unless `--allow-tso-users`) types
`script scripts/shutdown` into the panel: `F BSPPILOT,SHUTNOW` → `$PJES2` → `Z EOD` → `QUIESCE` → stopall/sysclear/quit.
Waits for the process to exit; never kills it. **Stuck for minutes after `BSPPILOT - ENDED`:** `/d a,l` shows `NET` still there after `IST133I VTAM TERMINATION IN PROGRESS` (seen twice on 2027-01-01, cause unknown). With the owner's approval
`console.py --force "/Z NET,CANCEL"`; the rest then runs by itself. Manual: TSO `SHUTDOWN` as HERC01/HERC02.

## Backup / recovery  (approval for restore)  — verified
Cold only (Hercules stopped). `uv run scripts/backup.py create` → `tk5-<ts>.tar.gz` + `.sha256` (282 MB, ~4 s);
`verify ARCHIVE`; `restore ARCHIVE --confirm` checks the checksum, moves current dasd/conf/... to
`pre-restore-<ts>/`, extracts. Restore was tested against a scratch `MF_HOME` copy: restored DASD byte-identical.
Newest backup: `tk5-20270101-145913.tar.gz`, made just before the disk setting of D-051, checksum verified, not restored yet; after restoring it copy `tk5.parm` and `tk5_lab.cnf` from
`config/tk5-hardening/local_conf/` and add the three access rules of D-052 again (they are newer than this backup). Undo those rules (approval):
`uv run scripts/submit.py config/rakf/rules-undo.jcl` (puts the member PROFOLD back and activates it; not run yet). Last one restored and used: `tk5-20261230-103214.tar.gz` (300 MB; hardening, banking, KICKS and the online pilot). Checksum verified,
restored and used (plan 01, docs/reviews/evidence/PLAN-01-acceptance.md). Older: `tk5-20261229-172903.tar.gz` (before KICKS).
Go back to a backup: `shutdown.py --confirm`, `backup.py restore ARCHIVE --confirm`, `ipl.py`, `status.py` (exit 0). Work
done on MVS after the backup is lost; the replaced files stay in `pre-restore-<ts>/`.
New Mac or empty directory: `MF_HOME=DIR uv run scripts/backup.py restore ARCHIVE --confirm`, then `MF_HOME=DIR uv run
scripts/ipl.py`. Only while the normal MVS is down: `MF_HOME` alone keeps the normal ports, so jobs would go to the normal MVS;
to run beside it use a staging copy. Needs only Hercules 4.9.1, tmux and s3270/c3270; TSO passwords are the ones in the backup.
The hardening files are also in `config/tk5-hardening/` (copies; the active ones are in the installation).

## Job with unknown outcome
After a timeout, a crash or Ctrl-C a job may still be queued, running or finished on MVS. Its record stays in
`~/mainframe/.locks/inflight.json` (copies: `staging/<name>/locks/`) and every further submission is refused with exit 3, read-only jobs
included. Do not repeat the command. `uv run scripts/inflight.py` shows the job and what MVS wrote about it.
- Finished: `inflight.py resolve` saves its output as evidence and allows submissions again. Look at the result before the next step; a
  business day that stopped this way continues with the rules under Banking batch.
- Queued or running: wait, then `resolve`. Nothing is cancelled or repeated automatically.
- No JES2 number: that is not proof that MVS did not get it. Check `console.py '/$DN'` and `'/d a,l'`. Only when it is not in the system
  (never read, or purged by an approved operator command): `inflight.py discard --confirm`.
- MVS restarted since: the printer files and the console log start again, so a job that had finished leaves no trace there. Never conclude
  that it did not run. Check its data (SYSCTL and reports for a banking job) before `discard`. `shutdown.py` refuses while a record is open.
- `resolve` reports RC 4 as OK. BKREST needs RC 0: with RC 4 run the restart again.
- Not recorded: jobs sent with `tso.py run "SUBMIT ..."`, and scripts of commits before 7235d53. Do not use these for jobs that change data.
Closed records: `results/inflight/`. Demonstration on a copy: submit `tests/recovery/append_slow.jcl --timeout 3`, try `append.jcl`, resolve,
then `show.jcl` prints exactly one record.
One s3270 action is given up after 60 s; the TSO session then stays on MVS: log on with `USERID RECONNECT` and log off.

## After a crash of MVS or Hercules
Do the steps in this order (tested: `tests/online/recovery.py`, D-032).
1. Start MVS: `ipl.py`. Nobody logs on to the banking application yet.
2. `inflight.py` shows the job that was running. JES2 may still have it and run it again: `console.py '/$DN'` and `'/d a,l'`. If it is there,
   wait until it has ended, then `inflight.py resolve`. `NOT OK` with `CUT OFF` means the crash stopped it halfway: its data is as unfinished as
   that of a job without output. If it is not there after a minute: `discard --confirm`; step 4 repairs its data.
3. `obank.py run OBVERFY`, then `obank.py run OBLIST`: which requests exist, and which day the online view shows.
   PENDING not found: the crash hit OBPENDX or OBARCH; run `obank.py run OBPENDR` first (below).
   PENDARC not found: the crash hit OBARCX; `run OBARCR` first.
4. A batch day was running or had just ended: `obank.py day DATE --restart` (or `bank.py`); it starts again from the backup of the day.
   Refused: run `obank.py day DATE`. If the day had not been opened, it runs now. Refused with `NOT AFTER LAST COMPLETED DATE`: it was completed.
   Then check it: `obank.py run BKREC --date DATE` compares backup, history and masters.
   - RC 0, and `datasets.py show 'HERC02.OBANK.HIST(0)'` shows records of DATE (none if nothing was posted): complete. Run `obank.py run OBDONE --date DATE`; it must end with max RC 0.
   - Any other result of BKREC, history of an earlier day, or RC 4 of OBDONE (requests of the day without a result): records of the day are missing. Do not go on. Restore the
     last cold backup (approval); everything after it must be entered again.
5. **Requests of the last minute may be missing although the teller saw RECORDED** (Hercules writes to disk every second since D-051, every 10 seconds before;
   after a power failure of the Mac it can be more). Before anyone enters
   a new transfer, each teller compares the numbers written down with the list of step 3. Status `I` means that only the number is there: the
   transfer was lost, finish it with menu option 3. A number that is not in the list may be in the
   archive: ask for it with menu option 3. Only if that says `NEVER ISSUED` was it lost: enter that transfer as a new one. Do not wait with this: a lost number is given out again.
A user cancelled by the operator: only steps 3 and 5 (menu option 3 with the number); nothing confirmed is lost.

## Online request file: full, or without control record
- Menu option 2 answers `REQUESTS ARE NOT AVAILABLE NOW` although inquiry works: PENDING is full. End all sessions, `obank.py run OBPENDX`, then the teller asks
  for a new number. Size: `--records "PRIMARY SECONDARY"`, default 4000 2000 (OBINIT makes 2000 1000; the second time give more).
  Failed: PENDING is unchanged, run it again. Does it not start because PENDING is not found, run `obank.py run OBPENDR`,
  then `run OBLIST`. The control record is the last one copied: if its line (LAST NUMBER ISSUED) is there, all requests are. If it is not, the
  copy is damaged (possible only after a crash): do not run OBRECTL, restore the last cold backup (approval).
  DEFINE fails each time: TSO001 has no room for the old and the new file together. PENDING stays as it is; make room there first.
- `NO CONTROL RECORD`, or everything is `NOT AVAILABLE NOW`: first `obank.py run OBLIST`: are the requests there? If there are none, stop and find out why (OBRECTL refuses). Then `obank.py run OBRECTL` and
  `run OBDONE --date` for the last completed day (OBRECTL prints it); the online view opens after that. During a day finish the day first
  (`day DATE --restart`; its OBDONE fails), then these two. A number that was issued but not used before the loss can be given out again.

## Online request archive (D-034)
After a completed day, all sessions ended: `obank.py run OBARCH` (it pauses for 15 seconds before the last step). Do it regularly, and when the inquiry says
`TOO MANY REQUESTS, NO TOTALS`. **After a crash not before step 5 above is finished**: it would let numbers expire that a teller still has to finish.
- RC 16: a day is in progress, or OBDONE or the control record is missing (the job output says which); nothing was changed.
- Failed: run it again. It does not start because PENDING is not found: `run OBPENDR` first, then check as after OBPENDX (is the control record in OBLIST?).
- Step ARCHIVE fails each time: the archive is full. `run OBARCX` makes a larger one (`--records`, default 60000 30000); if that then does not start because
  PENDARC is not found: `run OBARCR`. Then `run OBARCL`: its last line must be LAST NUMBER ISSUED, or the copy is damaged (only after a crash): restore the last
  cold backup (approval). DEFINE fails each time: TSO001 has no room for the old and the new archive together.
- `run OBARCL` lists the archive. PENDING gets its default size again (4000 2000).
- An existing system gets the empty archive once with `run OBARCIN`, before the new programs are used. Never run OBINIT alone on a system with an archive:
  numbers would start at 1 again. `reset` is safe.

## Batch status (D-038)
Menu option 8 (HERC01) shows the control record of the batch, the state of the online view and the command to run next; option 7 with
LIST `R` shows the reconciliation report. Nothing is started from the screen: a day needs the files that every open session holds, so it would wait for its own
terminal. End all sessions, run the command on the Mac, log on again. A session also holds SYSCTL: a batch job started meanwhile waits until the session ends
(after a timeout: `inflight.py`, never submit again).
RECONCILED `NO` means not run yet, or failed: the control record does not say which. A failed BKREC stops `obank.py day` and is seen only in its printed report on the Mac;
list `R` holds completed days only.

## Customer copy (D-035)
`obank.py run OBCUSIN` makes the copy that the customer search reads: once on an existing system before the new programs are used, and again after
BKLOADM. OBDONE refreshes it after every business day.

## Online history (D-037)
`obank.py run OBRPTIN` creates the file REPORTS that menu option 7 reads: once on an existing system with no day in progress, before the new programs are used. OBDONE fills it from the day's
results; the history starts with the first day after that. It only grows, a month end needs some lines for every movement.
- Step LOAD of OBDONE fails each time: the file is full and the screens stay closed. `run OBRPTX` makes a larger one (`--records`, default 60000 30000), then
  `run OBDONE --date DATE`. OBRPTX failed: run it again. It does not start because REPORTS is not found: `run OBRPTR`.
- Step VIEW says `ONLINE HISTORY IS INCOMPLETE`: run OBDONE again.

## Type of a request (D-036)
`obank.py run OBTYPE` gives requests recorded before plan 13 the type transfer: once on an existing system, after the build and before the new programs are used. Both steps
must end with RC 0; otherwise, or after a crash meanwhile, run it again: it changes only what has no type. Until then OBEXTR refuses with `REQUESTS WITHOUT A TYPE` and menu
option 3 with `THIS REQUEST HAS NO TYPE`. If only the archive has such requests, OBEXTR cannot see it; `run OBARCL` shows a blank type then.

## Online access (D-033)
`banking/online/access.txt`: user in columns 1-8, role in 10 (T teller, S supervisor), up to five accounts from column 12, one blank between them.
Change the file, end all sessions, `obank.py run OBACCES`. It replaces the whole list; users in
alphabetical order, each once; a wrong card changes nothing (RC 16). `ONLINE BANKING IS CLOSED` without a batch job running: the list is missing, run it. A user who is not in the list, or
everyone while the list is missing, gets nothing. No passwords here: identity is the TSO logon.

## Staging copies (tests)
`uv run scripts/staging.py create ARCHIVE` restores a backup to `~/mainframe/staging/a` and adds 10000 to every port;
`--name b` / `c` give two more (+11000, +11200). Each has its own disks, lock, tmux session (`mvs-a`) and evidence
(`results/staging-a/`), so they run beside the normal MVS. Any script: `uv run scripts/staging.py [--name b] run ipl.py`,
`... run obank.py reset`, `... run shutdown.py --confirm`. Terminal: `c3270 127.0.0.1:13270`. About 6% of one CPU core and 45 MB
memory each when idle.
Reset and test commands refuse to run against the normal ports without `--confirm` (exit 5, nothing changed); on a copy they
need none. The same holds for `run OBINIT` and `run BKLOADM`, which load start data over the existing data. `submit.py` sends any JCL
as it is: read the deck first. Evidence files, console lines and screens are masked: job-card passwords and every password the script has used become
`********`. `status.py` exit 2 also means that the listeners could not be inspected: treat it as exposed until it is explained.
Never shift a copy's ports by hand: Hercules waits for a port in use and cannot shut down until that port is free.
Whole acceptance suite: `uv run scripts/acceptance.py` (needs the three copies running). The normal MVS gets no test job, so its data stays.
After a program change, build it on the copies first, then on the normal MVS.

**Do not restore the older `tk5-20261228-235816.tar.gz` and IPL without redoing the hardening.** It was taken before it: `local_conf/01` in it is the original and `tk5.parm`, `tk5_lab.cnf` are missing, so listeners open on all
interfaces; TSO passwords go back to the public TK5 defaults; all HERC02.BANK datasets are lost. Before the IPL, copy
`local_conf/{01,tk5.parm,tk5_lab.cnf}` and `local_scripts/SCR101A_lab` back from `pre-restore-<ts>/` or the current
installation; afterwards run `status.py` (must not exit 2), change the passwords and rebuild the banking environment.
Undo the 2026-12-28 hardening: restore `local_conf/01.orig-20261228` over `local_conf/01` and delete
`local_conf/tk5.parm`, `local_conf/tk5_lab.cnf`, `local_scripts/SCR101A_lab`; restart.

After an evaluation run on MVS with `teardown rc` other than 0, the load library of that copy still holds the programs of the task, planted faults included. Free it (`bank.py compress`) and build every batch
program again (`bank.py build ...`) before any other test. On 2026-12-31 copy b kept the fault of task T02 (fee charged twice) that way, and the volume case found it.

## TSO credentials (macOS Keychain)
Store once (prompts for the password; it never appears in shell history, argv or env):
```sh
security add-generic-password -U -s mainframe-lab-tso -a HERC02 -w
```
`tso.py` reads it with `security find-generic-password -s mainframe-lab-tso -a HERC02 -w` (the item is in the login
keychain; `security` is in its access list, so no GUI prompt), passes it to s3270 over a pipe, and never prints it —
TSO password fields are non-display, error messages name only the s3270 action. Rotate (verified 2026-12-29): log on
in c3270 and answer `ENTER CURRENT PASSWORD` with `current/new` (RAKF PTF RRKF002; 1-8 chars A-Z 0-9 @ # $; RAKFPWUP
applies it), log off, then rerun the `add-generic-password -U` command with the new password.
HERC02's logon proc starts ISPF; tso.py exits it with `X` to reach READY. One logon per user: a stale session gives
IKJ56425I IN USE - `LOGOFF` it, or cancel with `console.py --force "/c u=herc02"` (human-run). Remove: `security delete-generic-password -s mainframe-lab-tso -a HERC02`.
Never put the password in files, environment variables, prompts to Claude, or command lines.
Batch jobs: RAKF runs card-reader jobs as PROD (no dataset writes). A job card with `USER=HERC02` (own continuation
card) gets `,PASSWORD=` from the same Keychain item at submit time (`jobs.with_credentials`, upper-cased). JCL files
containing `PASSWORD=` are refused. JES2 prints `PASSWORD=` blank in the listing; a dummy value was found in none of
job output, prt00e/prt00f, hardcopy or hercules.log. The value does pass through the JES2 spool (MVS DASD, outside git).
After a job fails with IEF722I (bad password) the next USER= job fails IEF174I once (observed twice; cause not
identified), then OK. SYS1.DUMP is full since then (IEA994E); clearing it needs an approved operator command.
TK5 default passwords (publicly documented) were changed for HERC01-04 and IBMUSER on 2026-12-29; HERC02 is in
Keychain, and since the online pilot also HERC01 (two-user test).
Logon flow (verified): connect → Hercules logo, keyboard locked → `Clear` → VTAM USS screen `Logon ===>`.

## Online banking pilot (KICKS, HERC02.OBANK.*)
Operate it: docs/online/DEMO.md (with recovery table). Install: docs/online/INSTALL.md. `uv run scripts/obank.py reset --confirm`,
`day YYYYMMDD [--restart]`, `run OBLIST`; tests: `uv run scripts/onlinetest.py [main] [guards] [concurrent] [extract]`;
workflow cases with expected answers (contract for new versions): `uv run scripts/equivalence.py --show`, played with `scripts/staging.py run equivalence.py [CASE]`. It never touches
HERC02.BANK.* except to read the programs in its LOADLIB.

## Banking batch (HERC02.BANK.*)
- Fresh test environment: `uv run scripts/bank.py reset` (on the normal MVS: `--confirm`; deletes all HERC02.BANK.* data except LOADLIB), then
  `bank.py run BKINIT`, then `bank.py run BKLOADM --file ACCOUNTS=... --file CUSTOMERS=...`.
- Build programs: `uv run scripts/bank.py build BKPOST [...]` (subprograms before their callers).
- Run a business day: `uv run scripts/bank.py day YYYYMMDD --transactions FILE`. Evidence: results/bank/DATE-*.json
  (JES2 job numbers, RCs, report paths). A completed date is refused by BKVAL (RC 16, reason in its report).
- SYSCTL records the last completed date and the day in progress (set by BKBKUP, cleared by BKCOMIT).
  The guards refuse unsafe actions with RC 16 and say why (BKVAL report, or BKCTL lines in the job output).
- SYSCTL also holds the stage of the day (BR-O05): OPENED (BKBKUP or a finished BKREST) -> POSTING -> POSTED (BKPOST) -> INTEREST ->
  INTDONE (BKINT); RESTORE while BKREST runs. BKPOST needs OPENED and BKINT needs POSTED; otherwise the CHECK step ends RC 16 with
  `OUT OF ORDER OR ALREADY RUN` and nothing has been changed. Never work around it: the only way on is `day YYYYMMDD --restart`.
- Failure in BKVAL (before BKBKUP): fix the input, rerun `bank.py day YYYYMMDD`.
- Failure in or after BKBKUP's backup (abend, RC 8 from BKREC or BKSTM, BKCOMIT abend): find the cause first,
  then `bank.py day YYYYMMDD --restart` (BKREST restores both masters from the day's backup, reruns BKPOST..BKCOMIT).
  A plain `day` for that date is refused while the day is in progress.
- BKBKUP failed in its backup step (day not yet in progress): rerun `bank.py day YYYYMMDD`.
- BKREC prints BR-R05 or BR-R06 only when it fails: the number of errors and the first one. DIFFERS = the history record is not what was asked
  for, MISSING = no such record, EXTRA = a record nobody asked for, REJECT = a reject that is not right, RULE = posted although the
  account was not active or the money was not there. Only the first error of an account counts: the running balance is compared too, so later
  movements differ as well. Compare the input file, the rejects (BKEXC) and WORK.HIST (BKHLIST, HIST=WORK.HIST) for that sequence number. The masters are wrong or unexplained: find the cause, then
  restart the day (BKREST). Never correct a balance by hand.
- BKCOMIT closes a day only when it is complete (BR-O06): interest done, BKREC passed, BKEXC printed, at month end BKSTM passed. Refused with
  `DAY IS NOT COMPLETE`: run the missing job; if BKSTM stopped or failed, only `day YYYYMMDD --restart` goes on (it may run once per posting).
- BKCOMIT abended (for example SD37 on the new history generation): the generation is deleted and the day is still open. Fix the cause and
  run `bank.py run BKCOMIT --date YYYYMMDD` again (tested: case commit_restart).
- SYSCTL is rewritten in place and changed last. If it is ever damaged, every guard refuses ("SYSCTL EMPTY OR DAMAGED"): rebuild the record by
  hand from the last history generation (`bank.py run BKHLIST --set HIST='HIST(0)'`) and the backups, with approval.
- After a system failure or cancel during BKCOMIT, before anything else: if SYSCTL says the date is closed, `bank.py run BKHLIST --set
  HIST='HIST(0)'` must show its movements. If it does not, the generation was lost: run no further day (the next BKPOST deletes WORK.HIST, the
  last copy) and copy WORK.HIST to a new generation HIST(+1) with IEBGENER.
- A day in progress cannot be abandoned (for example a wrong but valid transaction file): it can only be restarted
  and completed. Reversing it needs a manual procedure (BKREST, then clear the in-progress date) - not provided in v1.
- Environments created before D-017 lack the BKINIT-created validation outputs: `bank.py reset`, then BKINIT.
- Tests: `uv run scripts/banktest.py [case]` (about 10 minutes for all cases).

- A build ends with `LKED ABEND SE37`: the load library is full of old copies. `uv run scripts/bank.py compress`, then build again. Not while a job or session uses the library.

## .NET online bank (no MVS, D-041)
Start, stop, data and parts: [modernization/online/README.md](../modernization/online/README.md). It does not need MVS and cannot reach it. Tests: `uv run scripts/equivalence.py --impl dotnet`,
`uv run scripts/webtest.py`. If port 5080 is taken, use `--port`. If it does not start because the data is damaged, move the data folder away; it is never repaired or replaced by itself.
A business day that stopped: `Bank.Operator status` names the day in progress, then `restart` with that day. Nothing in progress but the day is completed and not shown: `publish`.
Nothing in progress, the day not completed and requests "In batch": it stopped before its first job; give `day` with the same date again.

## Golden masters (Phase D, D-018)
1. Commit the code, then run `uv run scripts/banktest.py` (must pass; the run records the commit, no `-dirty`).
2. `uv run scripts/golden.py capture results/banktest/RUN.json [CASE ...]` writes candidates to
   results/golden-candidates/<case>/ and prints each manifest digest.
3. Independent QA review of each candidate against docs/banking/REQUIREMENTS.md, written to docs/qa/, naming
   the case and the digest with its verdict.
4. `uv run scripts/golden.py accept CASE --review docs/qa/FILE.md` copies the candidate to tests/golden/CASE/.
5. From then on banktest compares every report with the golden master (`GOLDEN match`); a difference fails.
   Never delete or replace a golden master to make a test pass: find the cause. A deliberate behaviour change
   needs a requirements change, a human removing the old golden master, and a new review (plans 05-18: D-028).
`uv run scripts/golden.py status` lists golden masters and candidates.
Commit an accepted golden master before the next capture: uncommitted files under tests/ mark runs `-dirty`.
Only banking/, scripts/ and tests/ count for `-dirty`; a requirements change alone does not mark a run.

## Troubleshooting
- `timeout: JES2 did not read NAME` → reader 00C / JES2 (`devlist 00C`, `/$DU,RDR1`).
- `timeout: ... is JES2 job n but its output was not complete` → `console.py "/$DJn"`, `"/$DU,PRT1"` (must be class A, not halted).
- `report (SYSOUT=Z) not found on PRINTER2` → `"/$DU,PRT2"`.
- PRINTER3 (3211, class X) halts with `$HASP190 SETUP` until `$SPRT3` — not used by the tooling.
- RC=0 but no output: look for `IKF999I` (missing DD); the parser treats it as failure.

## Known IPL noise after hardening
HTTPD abends S0C1 and FTPD ends with `FTPD056E ... NOT LISTENING ON PORT 2121` at every IPL (TCP/IP disabled).
Harmless; a clean fix needs an authorised edit of `SYS1.PARMLIB(STARTSTD)` (DECISIONS D-009).

## Independent QA (plan 18, D-039)
`uv run scripts/qarun.py COMMIT CHECK [NAME] [--copy c]` clones the commit, runs one named check on the clone and writes everything to `results/qa/<commit>-<time>-<check>/`. Verdict in
`report.json`: PASS, FAIL, or INVALID when the source is not what it was before. The QA agent has no other way to run a program (`.claude/hooks/qa_bash_guard.py`).
Old runs may be deleted; a report that a review names should stay.

Enforced by the macOS sandbox, and proven again before every run: no write outside the output folder (a check on MVS also writes the lock file of its staging copy), and no
direct connection, except to the three ports of the chosen staging copy (`web`, `pages`: except on port 15080 or 15090, for the application it starts itself). Also refused: signals to programs outside the check (so it cannot stop a Hercules), and all
macOS services except the Keychain, user names and the log. The QA agent's guard refuses every command it does not know, and everything a shell can do beyond starting a command.

Not covered, so no claim of complete isolation:
- The check can read whatever the Mac user can read, the Keychain passwords of the test users included.
- The rules are a list of what is open, and Apple documents them poorly. Tried and refused: starting jobs through launchd, tmux, remote control of applications, signals.
  The checks come from a reviewed commit; this stops mistakes and shortcuts, not a determined attacker.
- A program on the staging MVS may give commands to its own Hercules (`DIAG8CMD ENABLE` in the TK5 configuration), and that Hercules is not confined. Not tried.
- A check on MVS changes the data and load modules of that staging copy; two checks on one copy wait for each other.
- `sandbox-exec` is marked deprecated by Apple. If it stops working, `qarun.py` refuses to run anything.
- One unit test (of the evaluation tool) needs `ps` and is skipped inside the sandbox, with the reason.

## Blind experiments (plan 24, D-044)
Method and limits: evaluation/blind/README.md. Before a batch, and after an update of macOS or Claude Code: `uv run scripts/blind.py probe`, `control` and `private`, all exit 0.
A line `OPEN` means that the box does not hold: run no session until the cause is found. Exports for a session lie in `/Users/Shared/legacy-discovery` and are deleted afterwards; that folder is empty between runs.

Discovery (plan 25, D-045): `uv run scripts/discover.py control` costs nothing. `run` is paid: it needs the owner's approval, then the new number of `runs` in evaluation/blind/discovery/config.json, committed.
After a run: `discover.py check RUN`, `discover.py record RUN` (for the reviewer) and `blind.py private`. The raw record stays in `~/mainframe/evaluator-private/runs/`; do not read the answer before the rubric of plan 26 is frozen.
The key comes from the environment variable `ANTHROPIC_API_KEY`; only the relay outside the box uses it.

Build from the contract (plan 31, D-050): `uv run scripts/build.py control` and `probe` cost nothing. `run` is paid: owner's approval, then the new number of `runs` in evaluation/blind/build/config.json, committed. On an idle Mac: `run`, then `judge RUN` once,
then `record RUN`; a reviewer answers evaluation/blind/build/REVIEW.md. `show RUN CASE` shows a public case to people. What was built stays in the private folder.

Scoring (plan 26, D-046): first freeze rubric and atoms by commit and `blind.py private --seal`, then two readers map the answer without seeing each other's map (`~/mainframe/evaluator-private/runs/maps-N/`, new number per run),
then `score.py compare ONE TWO`; a third reader decides the differences; `score.py run MAP` gives the scorecard. Whoever has read atoms or answers takes no part in a later discovery session.
