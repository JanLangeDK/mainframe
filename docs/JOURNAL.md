# Journal

## 2026-12-28
- Discovery: Hercules pid running from terminal ttys000 (panel), MVS initialised 23:16, HERC01 logged on via c3270.
- 35 TCP listeners on `*`; HTTP console 8038 noauth; SHCMDOPT DISABLE (no host shell from console); macOS firewall off.
- Verified pipeline: 3505 reader → JES2 → PRINTER1 (00E, class A) → prt/prt00e.txt. PRINTER2=00F class Z, PRINTER3=002 class X.
- COBOL = IBM ANS COBOL-68 IKFCBL00; procs COBUC/COBUCG/COBUCL/COBUCLG/COBULG/COBUPC/COBUPCL in SYS2.PROCLIB.
- Probes: standalone COPY rejected (IKF1041I); COPY needs LIB; DISPLAY w/o SYSOUT → IKF999I with RC 0; S0C7 format captured.
- Bug found+fixed: generated JCL card 72 chars → IEF618I/IEF621I (col 72 = continuation). Added lint.
- PAYROLL compiled RC4 (3 justified warnings), report matched hand-derived expected output on first MVS run.
- Regression 5/5 PASS on MVS; mutation (wrong expected value) correctly FAILS with diff.
- Modern Python: 5/5 identical + 2,000 and 20,000-record differential runs byte-identical to MVS.
- Side effect: TSO logon probe for HERC02 disconnected at password prompt → `IKT108I ... WAITING FOR RECONNECT CUU0C1` (self-expiring).

## 2026-12-28/29 — hardening and lifecycle
- Throwaway Hercules (no DASD, spare ports) proved: `lhost=127.0.0.1` works for 3705/2703; reader `127.0.0.1:port` works;
  CNSLPORT `127.0.0.1:port` works; CTCT and HTTP cannot bind an address; `HTTP STOP` in config removes the listener;
  daemon mode quits on stdin EOF; tmux send-keys + `-o` log works as a console.
- Graceful shutdown via shutdown.py (HTTP channel) 103 s. Cold backup 282 MB verified; restore tested on scratch MF_HOME.
- Hardened config (local hooks only). First IPL: 31/31 listeners loopback, but log showed HHC00890E — facility
  disable order wrong, so only problem-state TCP/IP was off. Fixed order; shutdown via tmux (133 s); IPL 96 s;
  `facility query` → Disabled. HTTPD abends S0C1 / FTPD ends at IPL (documented, D-009).
- Parser bug found after midnight: IEFACTRT hour is blank-padded (" 0.07.39") → steps not parsed. Fixed + fixture.
- PRINTER3 (class X) halted for `$HASP190 SETUP`; released with `$SPRT3`. Report capture moved to class Z / PRINTER2.
- QA findings closed: exact report capture (trailing output, blank lines), trailing blank card, warning baseline,
  number-based correlation, new `inputedge` case. Mutants (trailing line, blank line, no ROUNDED) all FAIL.
- Concurrency: two simultaneous same-name submits → jobs 56/57, both correct. Reader down → exit 4; lock held → exit 4.
- Regression 6/6 on MVS; compare 6/6 + 20k byte-identical; CPU vs elapsed reported separately.
- Keychain round-trip verified with a dummy item (no GUI prompt); env-var password path removed.

## 2026-12-29 — TSO passwords
- First live `tso.py run`: Keychain held a new value MVS did not know -> `INVALID CURRENT PASSWORD`. Keychain stores, it does not set.
- Passwords changed by the human at logon with `current/new` (RAKF PTF RRKF002); each change shows one RAKFPWUP run
  in the hardcopy (HERC02, HERC01, HERC03, HERC04, IBMUSER). Defaults no longer valid.
- HERC02's logon proc (ISPLOGON) starts ISPF; tso.py waited for READY, timed out, disconnected without LOGOFF ->
  stale session, IKJ56425I IN USE. Fix: exit ISPF with X. Verified: logon, TIME, IEF126I LOGGED OFF, exit 0.

## 2026-12-29 — Phase A: USS logon race
- Symptom: scripted logon sometimes ignored the user ID (screen back to `Logon ===>`) or answered INPUT NOT RECOGNIZED.
- Ruled out with traces: typing (cursor 22,11 -> 22,17, keyboard unlocked), terminal (fails on CUU0C0 and CUU0C1),
  gap between sessions (fails with 10 s gaps), a redraw before Clear (screen not present before Clear).
- Cause: typing immediately after NETSOL draws the screen. No pause: 7/34 failed; 0.5 s pause: 0/20; via tso.py: 0/20.
  Likely NETSOL writes the screen before issuing its read (not proven inside VTAM). Fix: USS_SETTLE in terminal.py.
  Evidence: results/tso/fail-screen-before-fix.txt, results/tso/soak-20261229-081227.txt (20/20 exit 0). Pre-fix
  tallies (4/10, 1/12, 2/12 no pause; 0/20 with pause) were console output of scratch trace scripts, not saved.
  QA Phase A: PASS WITH FINDINGS (no critical/high); findings fixed or recorded here and in HANDOFF.
- `D TS,L` STARTING entry: a c3270 left at the TSO user-ID prompt; gone (0 users) after the window closed.

## 2026-12-29 — Phase B: capability probes
- RAKF: card-reader jobs run as PROD and may not create HERC0x datasets (RAKF0005) or read SYS1.SECURE (S913).
  JES2 blanks PASSWORD= in listings (dummy value checked in all outputs). User chose HERC02 for batch (D-015).
- Keychain password has lower case; TSO folds input, JCL does not -> IEF722I. Fix: upper-case when injecting.
- IEF722I followed by a valid USER= job -> IEF174I SYSTEM ERROR BEFORE JOB INITIATION + SVC dump; reproduced (97, 103);
  the following job is fine. Parser now reports IEF722I/IEF174I.
- datasets.py waited 60 s for a report after an abend and reported "timeout": report wait now only when steps ran
  without abend/JCL error (`Result.completed`), and failures print the full step summary.
- Probe mistakes fixed in my own JCL/source (not capability gaps): WTO needs a base register (IFO209); SORT needs
  SORTLIB=SORT.MVS38.SORTLIB; MERGE needs SORTOUT DCB (IER043A); REPRO needs key order; GDG needs model DSCB and (+2).
- VSAM: SYS1.UCAT.TSO has no suballocation space (IDC3025I) -> DEFINE ... UNIQUE on TSO001.
- ANS COBOL reaches a KSDS only through the ISAM interface; key must not start at byte 0 (IKF2180I).
- Result: 11/11 probes match hand-written expectations; mutating two expectations makes the runner fail (exit 2).
- Wrong claim corrected: I checked only TSO001 after the GDG probe. QA found the generations on TSO001-003:
  DELETE GDG FORCE uncatalogues but does not scratch them, and UNIT=SYSDA spreads over TSO001-003. User approved
  deleting the 6 leftovers (job 168, all IEF285I DELETED) and TSO001-003 as lab volumes. gdg.jcl now deletes
  generations by relative number; 2 consecutive full probe runs then left nothing (VTOC job 192).
- QA Phase B: PASS WITH FINDINGS (1 high, 2 medium, 5 low). Fixed: GDG repeatability, volume approval, anchored
  checks (line start), absent-PROD check, runtime errors fail a probe, COND=EVEN after a real abend (S806),
  probe.py removed from the QA allowlist, IEF174I wording. Recorded: one job per deck for credentials.

## 2026-12-29 Phase C: banking batch on MVS
- Built validation, posting, interest, reconciliation, statements, exceptions, backup/restore and commit jobs; chain
  runner and test runner. Every expected result derived by hand or from a model of the requirements.
- Failures found on MVS and their proven causes: BKPOST REWRITE after reading another key (IKF111I, RC 12, job 224);
  no OPEN EXTEND (IKF1017I); SORT never opens SORTOUT for 0 records (S001-4 in the next step, job 252 vs 257);
  job cards over column 71 after date substitution (now unit-tested); a 25-byte literal in a 26-byte header field.
- Design change: commit at the end of the day (D-016) after job 224 left a partial history generation with RC 12.
- Interrupted run proven real: SD37 on WORK.HIST mid-posting (job 594); restart reproduced the uninterrupted results.

## 2026-12-29 Phase C QA findings
- QA verdict PASS WITH FINDINGS. H1: restart/rerun relied on the operator; three scenarios could lose or double-post a day.
  Fixed with a day-in-progress date in SYSCTL and guards (D-017). The new guards case found a second problem at once:
  a refused BKVAL had already deleted and recreated empty validation outputs (QA L6), so the restart reconciled against
  empty totals (R02/R03 FAIL, job 804). BKVAL now rewrites BKINIT-created outputs with DISP=OLD.
- M1 proven: after SD37 the cluster stays open, REPRO ends CC 4 and IF LASTCC skipped the customer restore (job 710).
  With VERIFY first both REPROs run, RC 0 (job 987).

## 2026-12-29 Phase D: golden masters
- Tooling (golden.py capture/accept/status, banktest compare). Two capture attempts were refused and both refusals
  exposed real gaps: report-less jobs (BKBKUP/BKREST/BKCOMIT) were not representable, and the intended SD37 abend was
  recorded as RC 0 with no abend. Run records and golden masters now carry each job's highest RC and abends.
- QA review of all 10 candidates: ACCEPT. Accepted into tests/golden; the next run matched every case.

## 2026-12-29 Phase E: reverse engineering
- Deterministic analysers (cobolscan, jclscan, inventory) produce analysis/banking/{inventory,rules,risks}.json and
  README.md from the sources alone; hand-written interpretations and questions are kept apart and stamped with a
  hash of the statement they rely on, so a code change makes them stale (analyse.py --check fails).
- QA round 1 (PASS WITH FINDINGS, 2 high): OPEN OUTPUT on DISP=MOD was reported as an overwrite, and IF branches
  outside rule subprograms were missed. Round 2 (PASS WITH FINDINGS, no high): a nested IF was split into false
  OTHERWISE branches (BKREC.cbl:117) and the BR-S01 selection was hidden as loop control. Both fixed with tests;
  a requirement coverage table now shows every requirement traced (no unlinked ids).

## 2026-12-29 Phase F: modern implementations
- One contract for all (modernization/banking/CONTRACT.md, D-019): a CLI per legacy job, stdout = report, exit =
  max RC. `banktest.py --impl NAME` replays the 10 cases through it with the MVS scheduler rules and compares with
  the hand-derived expected files and the golden masters. Six implementations, each 10/10 with golden match:
  Python direct / semantic / architectural, C# (.NET 10), Java (OpenJDK 27, installed per A1), Rust (stdlib only).
- No implementation needed a behavioural fix to match the golden masters: the only failures were a compile error
  (C#: a class named like a record; Java: generic inference, serialVersionUID) and one crash (Python direct: job
  functions shadowing program modules, every job RC 1). Each simplification pass was re-verified 10/10. Differences that the fixtures cannot see
  are listed in modernization/banking/README.md (abend state, field overflow, error paths outside the cases).

## 2026-12-29 Phase F accepted, Phase G framework and QA round 1
- Phase F QA PASS WITH FINDINGS: dirty-code stamp extended to the modern implementations; new case `collation`
  proves EBCDIC sort order (an ASCII-sorting mutant passed the 10 old cases and fails this one).
- Phase G QA round 1 FAIL. Root cause: experiments ran in git worktrees of the lab repo, which contain
  evaluation/ (oracles, hidden data) and the full history (setup removals recoverable with `git diff HEAD~1`).
  Redesign: sandbox export without evaluation/ and with no history; protected paths restored before checks;
  Claude variants restricted to the lab's test/build scripts, project settings only, no MCP, subagent model forced.
- MVS CPU per phase: IEF374I names the procedure step (COB, LKED, GO) while the job record names the calling step
  (CL); classification now keys on proc step. Validation of all 10 tasks at fcd1201 passed.

## 2026-12-29 Phase G QA rounds 2 and 3
- Round 2 FAIL: agents could reach task data through lab scripts, printer history and editable harness code. User chose
  detection plus cheap blocks (D-020). Built: per-task allowlist, allowlisted environment, path refusal in the lab
  tools, tool-call review, checks in a clean copy of the start state, scripted adversary (`evaluate.py probe`).
- Claude Code ignores path rules on Glob, Grep and Write (permissions docs): Read/Edit rules plus the
  blockReads/WritesOutsideWorkingDirectories settings are the effective form.
- Without USER in the environment the claude.ai login is not found; without ANTHROPIC_API_KEY runs use that login.
- Round 3 PASS WITH FINDINGS. The detector would have invalidated honest runs (timeout, xargs, 2>&1, the qa agent's hook
  blocks): harmless unlisted commands are now only noted. Agent start, login and API failures and an unreachable
  mainframe are errors, not results. MVS checks build all programs from the check tree first.

## 2026-12-29 Phase G accepted, Phase H small round
- First real agent run failed in the harness: denial events carry `message` as text, the parser expected an object.
  Fixed in c717476; refused calls are now always listed. The rerun was clean.
- 8 runs (D-021), all passed. The team variant cost 3.8 times as much for the same pass result; its QA found coverage
  gaps the checks do not score. No skill was called in any run. Details and limits: evaluation/RESULTS.md.

## 2026-12-29 Phase I: final QA
- PASS WITH FINDINGS, nothing critical or high. Fixed: two test gaps (case fee_days; a once-ever fee and a half-even debit
  rounding were each caught by this case only), overstated Phase H conclusions, stale entry documents, token counts.
- Found: the only backup predates the hardening. Restore warning in RUNBOOK; a new backup needs approval.
- New cold backup taken with approval (tk5-20261229-164928.tar.gz, 292 MB, checksum OK); IPL 96 s; afterwards 31/31
  listeners on loopback, banktest posting and payroll 6/6 pass.

## 2026-12-29 Online pilot on KICKS 1.5.0
- Installed in own datasets, no system library changed. Four COBOL/BMS screens; a transfer is one pending record, posted by the
  unchanged batch. KICKS has no rollback, so nothing online needs one.
- QA round 1 FAIL (double posting, permanent block by a mistyped date, amount overflow). Rounds 2 and 3 found three more
  ways to mix up single jobs; each was reproduced first. Root cause of most: input validated earlier could still be posted
  after a newer extract. OBEXTR now empties it, OBDAYCK checks before a day is opened.
- Two users (HERC01, HERC02): a held task makes the other wait; the same id is recorded once.
- Test driver lessons: `READY` also matches ALREADY; TSO ignores Clear just after a full-screen program; a session left on
  another terminal survives for 60 minutes and can only be reached with RECONNECT.

## 2026-12-30 Improvement plan 01: recoverable baseline
- Restore into an empty directory failed to start: output directories missing. Fixed; backup with KICKS restored, started and tested (97/97).
- Three staging copies run beside the normal MVS; the whole suite takes 7 minutes instead of 20 and leaves the demonstration data alone.
- QA found that telling instances apart by the log file name missed a Hercules started by hand. The working directory is reliable.
- Lesson: copy c got ports the normal MVS already used (27411 + 10500 = 37911). Hercules then waits for the port forever, even during its own
  shutdown. It ended by itself once the normal MVS was shut down and freed the port. A unit test now compares all ports of all copies.

## 2026-12-30 Improvement plan 02: safe reset and local checks
- Resets and tests on the normal ports refuse without --confirm; the decision follows the ports, because that is where the jobs go.
- The listener audit used to report "0 exposed" when lsof failed. It now exits 2 unless every listener was read and the known ports were seen.

## 2026-12-30 Improvement plan 03: jobs with unknown outcome
- A timeout used to release the lock while the job could still run; repeating the command could post twice. Now the open submission blocks.
- First live attempt proved nothing: MVS was faster than the 0.5 s timeout. The demonstration needs a step that waits (DELAY).
- QA: printer files are emptied at every start of MVS, so "no output" after a restart does not mean "did not run".

## 2026-12-30 Improvement plan 04: a day is posted once
- Posting twice by hand was possible; only the balance check of BKREC could show it afterwards. The stage of the day is now in SYSCTL and checked before anything is deleted.
- The approved golden masters contained the double posting as "expected failure". Six were replaced after the user's approval and a new review.
- A golden master cannot show why a job was refused (the reason is on SYSOUT). post_once shows that nothing changed.

## 2026-12-30 Improvement plan 05: a day is closed only when it is complete
- BKCOMIT trusted the order of the scheduler. It now reads marks that the jobs themselves record after they passed.
- The demonstration, not the test suite, found that a validation for an extract opened the online day: BKCTL treated VALIDATE as an update.
- QA read further than the tests: after a skipped month end the next one could never be closed. The user chose to forbid skipping (BR-O07).
- Lesson: a changed comment is a changed analysis. Run analyse.py --check before committing, not only in the suite.

## 2026-12-30 Improvement plan 06: reconciliation follows every transaction and account
- BKREC compared totals only, so two errors that cancel each other passed. Two new programs derive the expected movements and follow every account.
- Normal posting cannot produce most wrong states. A direct test feeds them to the two programs (14 branches), because QA pointed at code no test reached.
- The day count of a case matters: a restart was impossible on a day whose validation had counted two (BR-R02). The hand-made expectation was wrong, not the program.

## 2026-12-30 Improvement plan 07: a day opens only with exactly its extract
- The old program was tested first: the day opened without its two requests. That is the proof the change was needed.
- A test that checks only "refused" can pass for the wrong reason. In the first run five refusals came from a day that was already open; the test now
  reads the message and the id.
- QA found by reading that a blank card hid the cards after it. It now has its own test.

## 2026-12-30 Improvement plan 08: status and balances belong together
- Two steps published a day: first the results, then the balances. The control record of the requests now says whether both are finished.
- The first run found an operating gap: after an abend VSAM refuses the file to the next reader (S03B) until it is verified. Job OBVERFY.
- QA found by reading what no stop had shown: one condition in the JCL let the balances be refreshed although the results had been skipped.
- Splitting the long test changed the order of two jobs and with it the meaning of a check. Noticed while reading, before the run.

## 2026-12-30 Improvement plan 09: real crashes on a copy
- The user approved cancelling a test user and force-stopping Hercules on staging copy c. Three systems beside it kept running.
- A crash showed what no program can repair: MVS had confirmed a transfer that Hercules had not yet written to the Mac's disk. Measured limit: about 10 seconds.
- The first repair jobs worked in every test and still failed QA: nobody had asked what happens when the repair itself stops halfway. Rule since then: build the
  new file first, touch the old one last.
- A lost line on a terminal looked like a failed banking test. Reconnecting to the stuck session showed READY; that settled it.

## 2026-12-30 Improvement plan 10: who may do what
- The user approved the roles. The hard part was ownership of a number that has no transfer yet: it is now written with its owner when it is issued.
- That change made an older instruction wrong: after a crash a number "in the list" no longer means that the transfer is there. The independent review saw it, no
  test did. Rule since then: when the meaning of a record changes, read every procedure that uses the list.
- A crash test failed because the crash took one job more than usual with it. MVS and the RUNBOOK were right, the test was too narrow.

## 2026-12-30 Improvement plan 11: the inquiry stays fast
- The first archive needed two jobs in the right order. The reviewer found the moment between them; one job with a pause of 15 seconds, longer than the disk delay
  measured in plan 09, replaced both.
- The crash test then failed because our own tool called a job OK that a crash had cut off. The rule "every step RC 0" is not enough; the job must also have ended.

## 2026-12-30 Improvement plan 12: finding a customer
- A search that hides customers must also hide them in its duration. The first version asked for the rights only when a customer fitted, so its time told a teller something.
- The test for an incomplete customer copy passed its preparation and still tested nothing: an earlier step had repaired the copy. The reviewer saw that my first
  correction would only have moved the fault. A preparation now stands directly before its check.

## 2026-12-30 Improvement plan 13: cash at the counter
- The batch already knew deposits and withdrawals, so the online part only had to record them. The work was in the old records: a request without a type must not be
  guessed. The extract refuses it, and one job gives it the only type it can have.
- The reviewer asked what happens when that job stops halfway. It changes only what has no type, so it can always be repeated; now a test proves it.

## 2026-12-30 Improvement plans 14-18: history, status, demonstration, evidence, confined QA
- The screens show what the batch printed, so the tests compare line by line with the print. The first version compared a few lines; the reviewer asked for all of them.
- A test of an incomplete file needs its fault made directly before the check. The mistake of plan 12 came back in a merge and was caught by the test itself.
- A list of forbidden commands was got around in three review rounds; `find` turned out to be another program than expected, with one more way to delete. Now only what
  is named is allowed.
- A person has not yet done the demonstration by hand; the automation has.

## 2026-12-30 Improvement plan 19: the contract for the .NET version
- The cases say what a bank must answer, not what a screen shows, so the same cases can later test a program without screens. Playing them on MVS corrected the author once:
  a peculiarity that I had read into the extract job does not exist, because the job checks the date first.
- The reviewer calculated every amount again and found none wrong, but found a sentence in the contract that contradicted the cases, and seven kinds of wrong program that would
  have passed all of them. Each now has a step. An expected answer that is right is not enough; the question is which wrong answer it would catch.

## 2026-12-31 Improvement plans 19A-22: the bank in .NET, and harder tasks for the AI
- The cases of plan 19 did what they were made for: the same expected answers judged COBOL screens, C# use cases and browser pages. They also found an error in the new program that no one had
  asked about, archiving before the first day.
- "No packages" was true in every file and false in the build: the SDK added one by itself, and the developer's Mac had it already. Only the reviewer's sandbox without internet showed it.
- Tests that read hidden attributes of a page would have passed a page with the wrong words. Now the words are compared.
- A test failed twice by chance for the reviewer. The cause was my own evaluation run on the same port at the same second; the reviewer could not see it. The program now waits for that one error.
- A solved task can stop being solvable: two evaluation tasks no longer worked with the grown repository. Validation belongs to every release, not to the day a task is written.

## 2026-12-31 Plan 23: six paid trials
- All six programs passed the hidden cases, also the one whose author never finished. Harder tasks were not hard enough; the grade and the confirmed findings told more than the score. The grade was less blind than planned: the reports of the directors mention their helpers.
- The only failed run failed through too much checking: a proof program of 36 minutes, started twice, against a limit of 60 minutes the agent had not been told.
- I first wrote that the failed run changed a rule because its test failed. The log says the opposite; the independent reviewer read it, I had not.
- The plain director called the QA agent without being asked. A comparison needs a variant that is told what not to do, too.

## 2026-12-31 Plan 24: a closed box
- The first box named what was closed. The reviewer found what I had forgotten: other terminal windows. Now it names what is open.
- Several "holes" were faulty attempts, and one "refusal" was too. An attempt counts only when it works outside the box.
- Claude Code returns the answers to parallel reads in changing order. The first control passed by luck.
- A planted fault from an evaluation stayed on a test machine, because a failed cleanup was only a number in a record. The old volume test found it.

## 2026-12-31 Plan 25: one paid discovery run
- 112 seconds and 0.35 USD of the allowed 5. The preparation took far longer than the run, and that was right: the reviewer stopped it twice, both times with reason.
- My own code told which rule the private variation changes. A secret is also given away by a file name.
- The repair of the money limit made a new fault: rejected requests counted as paid. A repair needs its own review.
- The compiler here takes one program per step; caller and subprogram are compiled one after the other into the same object file.

## 2026-12-31 Plan 26: the score of the discovery
- 37 of 41 facts complete, 4 in part, nothing wrong. The high score made the list of facts the weak point: overlaps, gaps, and "ambiguous" facts that the code does settle.
- Precision looked like a second result and was the same number again. The check of the 58 statements outside the list said more, and was not planned.
- Two readers agreed on nearly every fact and still cut and judged single statements differently. Publish both.

## 2026-12-31 Plan 27: planted faults
- Both faults were noticed, and the case made for interest was not the one that noticed the rounding. A test finds what its data touches, not what its name says.
- The task to find a fault gave itself away: the changed file was newer. Look at a riddle from outside before giving it to anybody.

## 2027-01-01 Plan 28: contract and independent tests
- Model and cases agreed at once, and still two rules were missing in both: they came from the same contract. Agreement shows equal reading, not a complete contract. Only somebody comparing with the old source found it.
- "Technical detail" is a judgement too. Before filing an open point as one, ask what happens to the money.

## 2027-01-01 Plan 29: evaluation tools
- I started a validation without checking that one task in the list uses MVS, and an old exception let it delete test data on the normal MVS. A rule for people is not enough: the tool must refuse.
- The plain `validate` command had been broken by a cache folder, unnoticed, because everybody named the tasks.
- A run taken out of the pass rate because it used no helper may simply have run out of time. Decide first whether a run failed, then what it says about the variant.
- The grader was asked what gave something away, and named its own session. Ask that question every time.

## 2027-01-01 Plan 30: block 1 of the comparison
- Every run passed everything again. Tasks that everybody passes measure cost, not quality; that was known from plan 23 and still cost a block to confirm.
- Replacing the names of helpers does not hide them: "the author did it, I reviewed it" tells enough. Blinding a report means looking at who speaks, not only at names.
- The money limit per run was never near: 0.97 of 2.80 USD.

## 2027-01-01 Plan 31: a build from the contract
- Passed at the first try, in two minutes and for 0.33 USD. The contract, the cases and the boxes took the hours before. An exact contract is the expensive part, not the code.
- The reviewer's "not ready" before the run was worth more than the one after it: what counts as passed had not been decided for a run that is cut off.
- Calling the compiler directly instead of a project build made the box simpler and the test faster: 0.4 seconds, and no script of the builder can run.
- A test that waits three minutes for retries of the provider says nothing more than one that fails at once.

## 2027-01-01 Plan 32: the report
- "Anybody can repeat it" was not true until somebody without our files tried. A copy from GitHub with an empty home folder takes a minute.
- A repair that makes a check pass has to be tried where it passed before, too: "0 of 0" looked like success.
- The table nobody had reviewed was the one with the errors, and it had been pushed already. Review before the push, also what is only a summary.

## 2027-01-02 Plan 33: controls for comparing ways of working
- The first scorer passed all its own controls and still accepted forbidden records: the controls knew only the mistakes their author had thought of. The reviewer's examples are controls now.
- Labels written by hand were wrong where the results were right. What a program can derive, a control should check.
- A checkout with a three-letter name failed a leak check by chance. Give checkouts the full name.
- One hung session made ten failures. Read the first failure, and what the others have in common, before repeating anything.

## 2027-01-02 Plans 33 (runner) to 40: controls for eight questions
- A new test replaced an older one because nobody looked whether the name was taken. Before the commit, compare with main: which existing files changed, and why.
- A control can expect the wrong number and confirm a fault: an interruption "costs one step more" was true only because the day began again. Ask what limit makes the number possible.
- Renew the checksums before trying a deliberate fault; otherwise the checksum finds every one and the controls seem to work.
- Names are what an agent can choose: a new key, another owner, a claimed version. What decides has to come from somewhere else.
- Whoever derives results from a rule finds its gaps: the curator of plan 38 found thirteen.
- Building on eight branches, each on top of the last, worked; one plan's checksum taking in the next plan's folder did not.

## 2027-01-02 Plan 33, block 1: a real model, 0.31 USD
- The estimate was 10 USD and two hours; it took 0.31 USD and two minutes. Small tasks are small: try the difficulty and the cost with one run before planning a block.
- All four runs were right. A test that everybody passes compares nothing.
- A unit test that calls the real start of something paid must bring its own settings; "nothing is approved" is a state that changes.

## 2027-01-02 Plan 33: the harder task is tried
- We made the arithmetic hard, and the model made no mistake in it. What it missed was the one open point without a hint in the text.
- A rule for "hard enough" must also ask whether the things compared can come out differently. Ours looked at the sum only.
- Three reviews in two arms passed the same wrong amounts: a reviewer who reads the same text misses the same gap.
- Deliberate faults in an incomplete copy are all "found". Always run the unchanged copy too.

## 2027-01-02 Plan 33: a task that is hard enough, and still a tie
- Both ways of working made the same nine mistakes. The model does not notice what seems settled, and no handover or review by the same model changes that.
- "Hard enough" is not "able to show a difference". Look at pairs, not at sums, before paying for a comparison.
