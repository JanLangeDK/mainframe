# Decisions

- **D-001 Batch over screens.** Submit JCL through the 3505 ASCII socket reader and read PRINTER1's file; s3270 only for
  TSO-only work. Verified end-to-end; deterministic and fast (20k-record compile+link+run+capture round-trip 4.1 s).
- **D-002 Correlate by JES2 job number** taken from `$HASP100 NAME ON READER1` in the hardcopy log (after a recorded
  offset, under the lock), then match printer separators on name *and* number. Replaces first-name-match (QA finding:
  stale same-name jobs). Concurrent same-name submissions verified to get distinct numbers.
- **D-003 No permanent MVS datasets.** Copybooks go into a temporary `&&COPYLIB` per job; source and data are instream.
  Nothing on DASD changes; no approval needed for compiles.
- **D-004 Success = parsed evidence.** RC alone is insufficient (IKF999I with RC=0 observed). Parser checks RCs, abends,
  JCL errors, skipped steps and IKF9xx.
- **D-005 Modern implementation in Python Decimal**, ROUND_HALF_UP to mirror COBOL ROUNDED; equivalence proven by byte
  comparison against expected results and actual MVS output.
- **D-006 Loopback-only Hercules (done 2026-12-28, verified by lsof: 31/31 listeners on 127.0.0.1).**
  Only TK5 local hooks changed (originals kept): `local_conf/tk5.parm` (CNSLPORT/RDRPORT on 127.0.0.1, own optional-device
  file), `local_conf/tk5_lab.cnf` (= tk5_default.cnf + `lhost=127.0.0.1` on all 3705/2703 lines, MVSDDT CTCTs removed —
  CTCT has no bind option), `local_conf/01` (`HTTP STOP`; disable `HERC_TCPIP_PROB_STATE` then `HERC_TCPIP_EXTENSION` —
  the reverse order fails with HHC00890E). Hercules HTTP has no bind address, so it is stopped rather than exposed;
  it is up for a fraction of a second while the config loads, before IPL. Firewall not relied upon.
- **D-007 Console channel = tmux + Hercules log.** ipl.py starts Hercules in tmux session `mvs` with `-o log/hercules.log`;
  commands are typed with `tmux send-keys`, responses read from the log. No listener; tmux socket is user-private.
  Daemon mode rejected: Hercules shuts down when stdin reaches EOF (observed).
- **D-008 QA isolation.** QA agent has no Edit/Write and a PreToolUse Bash allowlist hook (`.claude/hooks/qa_bash_guard.py`).
  Frontmatter hooks run only after the workspace trust dialog is accepted.
- **D-009 (proposed) Stop starting FTPD/HTTPD at IPL** by removing `COM S FTPD` / `COM S HTTPD` from
  `SYS1.PARMLIB(STARTSTD)` (started via `SYS1.JES2PARM(STARTSTD)` → `F BSPPILOT,SCRIPT=STARTSTD`). Needs an authorised
  job (HERC01 credentials) and approval; until then HTTPD abends S0C1 and FTPD ends at each IPL (no listener either way).
- **D-010 Report capture via SYSOUT class Z (PRINTER2).** The single report DD is captured exactly between JES2
  separators — blank lines, trailing output and missing lines are all compared. Replaces marker extraction (QA findings).
  Class X/PRINTER3 rejected: 3211 halts for forms setup ($HASP190). Trailing blanks are trimmed by the printer emulation.
- **D-011 TSO password only in the macOS login Keychain** (`mainframe-lab-tso`); env-var fallback removed.
- **D-012 Permanent lab datasets (approved 2026-12-29, A2).** Catalogued datasets under `HERC01.BANK.*` on WORK
  volumes; only catalog entries change; no volume init/delete. Temporary `&&` datasets for probes where enough.
- **D-013 Batch chain runner (approved 2026-12-29, A3).** JES2 3.8 has no inter-job dependency scheduling; a
  deterministic script submits each job only after the previous one's verified result, with restart from a named job.
- **D-014 Java in scope (decided 2026-12-29, A1).** `brew install openjdk` at the start of the Java step (Phase F).
- **D-015 Batch user HERC02 (decided 2026-12-29).** Least privilege; its password is already in Keychain. Replaces the
  HLQ in D-012: lab datasets are `HERC02.BANK.*`. VSAM clusters and GDG model DSCBs go on TSO001 (the volume of
  SYS1.UCAT.TSO, which owns HERC02); other data on UNIT=SYSDA = TSO001-TSO003. Amends A2 ("WORK volumes"):
  approved by the user 2026-12-29 after QA flagged the deviation.
  Password injected at submit time from Keychain; never in JCL files or saved JCL.
- **D-016 Commit the business day at the end of the chain (decided 2026-12-29).** BKPOST and BKINT write the day's
  history to `WORK.HIST`; the last job, BKCOMIT, copies it to `HIST(+1)` and writes the date to SYSCTL (BR-O02).
  Each job recreates its own `WORK.*` outputs and control file. Why: a failing COBOL step ends with an RC, not an
  abend, so conditional disposition does not delete a partial generation (job 224 left one); with the commit at the
  end, a restart (BKREST + rerun from BKPOST) cannot leave or duplicate permanent history. Trade-off: a failure
  inside BKCOMIT itself (between its two steps) needs the manual check in the runbook.
- **D-017 Restart and rerun guards (decided 2026-12-29, after Phase C QA finding H1).** SYSCTL gains a
  day-in-progress date. BKVAL refuses a new day while one is in progress, BKREST and BKCOMIT refuse any
  other date (BKORULE via BKCTL, RC 16). BKCOMIT becomes one COBOL step so an abend deletes the new history
  generation and the job can be rerun. Alternative rejected: trusting the operator to choose day vs restart.
- **D-018 Golden masters (decided 2026-12-29, Phase D).** Two layers per banking case: (1) expected files derived
  by hand from REQUIREMENTS (the specification check, written before the run), and (2) a golden master: every
  report every job of the case produced on MVS, captured byte-exact (trailing blanks trimmed, as the printer
  does) from a verified run on committed code. A golden master is promoted to tests/golden/<case>/ only with a
  QA review in docs/qa/ that names the case and the candidate's manifest sha256; an existing golden master is
  never overwritten by a tool. banktest fails on any difference. The golden masters are the shared fixtures
  for the modern implementations (Phase F). Alternative rejected: regenerating fixtures from the latest run.
- **D-019 Modern implementations share one job contract and the golden masters (2026-12-29, Phase F).** Each
  implementation is a CLI that runs one legacy job per call (modernization/banking/CONTRACT.md);
  `banktest.py --impl` replays the MVS cases through it with the same scheduler rules and compares reports,
  return codes and abends with the same golden masters. Only externally observable behaviour is compared;
  persistence format is the implementation's choice (files only). Strategy scope: all three strategies
  (direct translation, semantic, architectural) in Python, where they can be compared like for like; C#,
  Java and Rust implement the semantic strategy so the language comparison is not mixed with a strategy
  change. Trade-off: fewer implementations than 3 x 4, documented in modernization/banking/README.md.
- **D-020 Evaluation threat model: detection plus cheap blocks (user, 2026-12-29).** Agents run as the lab user
  with MVS access on the same machine, so permission rules cannot fully contain them (Phase G QA round 2: scripts
  open any path, PRINTER1 history holds oracle listings and removed code, editable scripts allow arbitrary code).
  Chosen: assume non-adversarial agents, block the cheap paths and detect the rest from the agent's stream-json
  tool calls; a run with a violation is invalid (counted failed, reported). Rejected for now: a separate macOS
  user + printer purge between runs (stronger, needs system and MVS config changes).
- **D-021 Phase H scope: small first (user, 2026-12-29; approval A5).** Tasks T02, T03, T06, T09 with variants `single` and
  `director-skills-qa`, model Sonnet 5.6, one run each (8 runs), claude.ai team login, stop when the recorded cost
  estimates reach 40 USD in total. Starts with a T03 `single` pilot; the rest only if the pilot is clean (it then
  counts). Trade-off: one run per cell gives an indication, not proof; more variants, tasks or rounds need a new
  decision.
- **D-022 Online banking: evaluate KICKS (user, 2026-12-29).** The IBM CICS investigation is closed (no legal media,
  CICS-FEASIBILITY.md). INTERCOMM is deferred (non-commercial licence, unproven 3270 login, no built application,
  recovery switched off). KICKS for TSO 1.5.0 is selected for a proof of concept only; MAP3270 stays the fallback
  (TP-MONITOR-FEASIBILITY.md). Reasons: CICS-style commands and BMS with our COBOL compiler, testable with s3270.
  Accepted limitations: KICKS has no rollback, journaling or backout and shares VSAM files by opening them one user at a
  time. Therefore online programs never change balances: a transfer is ONE pending record, and the batch posts it.
  Licence conditions: free use on the organization's secure computers, no warranty; object code is not modified;
  redistribution only free of charge and as the complete original package, so no KICKS file enters this repository.
  Scope, acceptance criteria and stop conditions: docs/online/POC.md. Adopting KICKS needs a new decision.
- **D-023 KICKS adopted for the laboratory (user, 2026-12-30).** Basis: the pilot (docs/online/POC.md) and the independent
  review (docs/reviews/). Not for real banking. Work follows docs/reviews/00-improvement-plan-index.md, plans 01-18 first; plan
  19 and later need their own approval. Shutdown, backup, restore and push are approved in advance for this work; configuration changes of the
  normal TK5, new licensed software and paid runs are not.
- **D-024 Tests run on staging copies (2026-12-30).** Up to three restored backups run beside the normal MVS (scripts/staging.py).
  Reasons: tests no longer reset the demonstration data, unaccepted programs never reach the normal system, suites run in
  parallel. Cost: a program must be built on the copies and, after acceptance, on the normal MVS; copies age until they are recreated.
- **D-025 Stage of the day in SYSCTL (2026-12-30, plan 04).** BKPOST and BKINT had no guard: run twice by hand they posted twice, and
  reconciliation did not always notice. An 8-byte stage in free bytes of SYSCTL (BR-O05), checked and set by BKCTL steps in the same job. Record
  length and existing data stay valid: a day in progress without a stage is refused and goes on with BKREST. The stage and the masters are not
  one atomic update; that is why "started" is written first and only a restore leads back. Serialisation: every such job holds SYSCTL
  DISP=OLD to its end. Rejected: an idempotency mark in each account record (larger change, does not protect history), trust in the operator.
  Consequence: BKPOST needs a BKBKUP first, also in tests.
- **D-026 A day is closed only when it is complete (2026-12-30, plan 05).** BKCOMIT trusted the scheduler: run by hand it closed half-posted days.
  Three one-byte marks in free bytes of SYSCTL (BR-O06) record what passed; BKCTL steps in BKREC, BKSTM and BKEXC write them. The date of
  the validation is checked against its control record before the backup. SYSCTL is now rewritten in place (OPEN I-O, REWRITE), so an abend can no
  longer leave it empty; BKCOMIT changes it as its last action. Reports stay free to run at any time because they are also used to
  investigate. Consequence: a failed BKREC or BKSTM job now also skips its recording step (scripts: exit 2 instead of 1).
- **D-027 A month end cannot be skipped (user, 2026-12-30, plan 05).** Statements cover one month; after a skipped month end the opening balances
  no longer fit and, with BR-O06, the next month end could never be closed (QA F1). Rule BR-O07 in BKORULE. Rejected: statements over
  several months (new report rule), manual repair of opening balances.
- **D-028 Golden masters in plans 05-18 (user, 2026-12-30).** An accepted golden master may be removed and replaced without asking again when a
  documented requirement change causes the difference, an independent QA review accepts the new one, and the plan's acceptance record
  lists it. In all other cases RUNBOOK applies unchanged.
- **D-029 Reconciliation of every account and transaction (2026-12-30, plan 06).** Totals agree when two errors cancel each other. BKREC now
  derives the expected movements from the validated input and the rejects (BKREXP) and follows every account from backup to master (BKRACC),
  with two sorts and one sequential merge, so the cost grows with the volume and no table can overflow. Compatibility: a passing report is
  unchanged; new lines appear only on failure. Limits: the fee and interest rules are the same subprograms as in posting (BKPFEE, BKIRULE), so an
  error inside them is not found here but by the hand-derived tests; validation itself and
  P01/P02 rejects of transfers are not checked again, and changes of other master fields (status, limit, rates, customer) or of history texts
  are not noticed. Funds and status are tested a second time in BKRACC, on purpose not with BKPRULE (QA M1).
- **D-030 A day is opened only with exactly its extract (2026-12-30, plan 07).** OBEXTR marks a request as taken and writes its card; the two
  cannot be one atomic step. An abend could leave requests taken without a card, or old cards behind; the day then ran without them and OBSTAT
  gave them back a day late. OBDAYCK now compares every request taken by the day with the validated input (VALID and VALREJ together), one to one
  and in order, before BKBKUP opens the day. Repair is always the same: run OBEXTR and BKVAL again; a taken request is taken again under its own id.
  Rejected: a batch number or total in a control record (one more thing that can be stale; the comparison needs no new data).
  Life of a request: P (recorded) -> E with the business date (taken; may be repeated or moved to another date until BKBKUP) -> A or R (result
  from history or rejects of that date). OBSTAT gives a request back to P only if its closed day shows no result.
- **D-031 The online view is closed while results and balances are updated (2026-12-30, plan 08).** OBDONE records results (OBSTAT) and copies the
  balances (REPRO) in two steps. A failure between them showed a request as POSTED, "balances include it", next to the old balance. The control
  record of PENDING now holds the state of the view: OBSTAT marks it UPD with the date before its first change; OBVIEW, the last step, clears the
  mark only if the copy equals the master record by record. While it is marked, menu, inquiry and transfer show only that the bank is closed, and
  no next day is extracted or opened. The inquiry names the business day of its balances. Repair is always the same: run OBDONE again; it posts
  nothing. Before OBDONE has started, the old balances and `IN BATCH` are shown: old, but consistent. Rejected: a separate control file (a second
  file for each transaction to open, and one more thing to restore); swapping two copies of the balances (dataset renames under KICKS).
  Exception: accounts that exist online but not in the master (only after loading other start data) need OBINIT, not OBDONE.
  Contract for later versions: docs/online/STATUS.md.
- **D-032 Recovery from serious failures (2026-12-30, plan 09).** Tested on staging copy c, genuinely unless said otherwise: a TSO user cancelled
  with PENDING open; Hercules killed during online work, when MVS had just got BKPOST, and right after a completed day; PENDING full. Simulated:
  control record lost, OBPENDX stopped halfway. Not tested as a crash: masters half changed (tested as abends since D-025). Rules that follow:
  - A file left open is refused by the next batch reader (S03B) until OBVERFY; online work goes on without it.
  - A killed batch day goes on with `day --restart` as long as the day is recorded as in progress, because it starts from the backup of the day.
  - **What MVS confirmed in the last seconds before a crash can be missing.** Hercules writes changed disk tracks every 10 s (`cckd dhint=10`).
    Measured with ten transfers: those confirmed 8.3 s or more before the crash survived, those at 5.3 s and 2.3 s were lost. This covers online
    requests with their numbers, and also a job that had just ended. An application cannot prevent it; procedure in RUNBOOK. A shorter interval
    is a change of the Hercules configuration and needs the user's approval. The figure holds when Hercules alone dies. After a power failure or
    a crash of macOS more can be missing, because Hercules does not wait for the Mac's disk (`fsync=0`); not tested.
  - PENDING full: the teller is told, nothing is lost. OBPENDX fills a new file and touches PENDING only when that is complete; stopped before that
    it is repeated, stopped before the last rename OBPENDR finishes it. (First version: a copy that was loaded back; QA showed that a second
    failure could lose requests.)
  - Control record lost: nothing is shown, recorded or extracted until OBRECTL adds one. It goes on after the highest number in use and leaves
    the view closed until OBDONE. (First version began again at 1: a new transfer equal to an old one was then taken for the old one.)
- **D-033 Who may do what online (approved by the user 2026-12-30, plan 10).** Teller: sees and debits assigned accounts, may transfer to any active
  account, sees and recovers own requests only. Supervisor: every account and request. Anyone else: nothing. Assigned now: HERC02 teller with 1001,
  1002 and 2001; HERC01 supervisor (`banking/online/access.txt`, no passwords).
  - The user is the TSO user that KICKS reports, never a field on a screen. One program, OBAUTH, decides; every screen program asks it before it
    shows or writes anything, also when its transaction is typed directly. No answer from the access file means no.
  - A number is written to PENDING with its owner when it is issued (status I); submitting changes that record. So a number that was not used yet is
    protected too, and the first user who asks for it cannot take it. A request a supervisor records for a teller stays the teller's;
    the supervisor's name is kept beside it.
  - A teller sees the totals of all pending requests of his accounts, because they explain the balance to expect, but not other users' requests.
  - Consequence: a full PENDING is noticed when a number is requested, before anything is typed.
  - Limit: this keeps users of the screens apart. It is no protection against a TSO user who wants to get around it: the datasets belong to HERC02 and can
    be read and changed at READY, the access list is allocated by the user's own session, and the KICKS debugger (KEDF) shows records. Real protection
    needs RAKF rules for the datasets, a user who only gets the application, and a start table without KEDF: a security configuration change, not made.
- **D-034 Finished requests move to an archive; the inquiry has a hard limit (plan 11).** The inquiry reads the whole request file, so its time grew
  with every request ever made. OBARCH moves requests posted or rejected before the last completed day, and numbers issued before it but never
  used, from PENDING to PENDARC. The inquiry reads PENDING only; menu option 3 looks in PENDING, then in PENDARC, with the same owner rules.
  - No index: a second record per transfer would have to be kept in step with the first one through every failure. A request stays one record.
  - The inquiry reads at most 20,000 records (the control record is one of them). Above that it shows the balance with its day, but no totals and no
    list, never partial ones. The remedy is the archive job.
  - The archive job writes the archive and a new PENDING, then waits 15 seconds, then gives the new file the name. A crash can undo about the last 10 seconds
    (D-032): without the pause it could take the new files and still keep the deletion of the old one. OBPENDX and OBARCX pause in the same way (OBWAIT, a small
    assembler program, because COBOL-68 cannot wait). After a power failure of the Mac more than 10 seconds can be missing; the pause does not cover that.
  - An unused number expires when it is archived. A recorded number can be asked for for ever and can never be recorded a second time.
  - Limits: PENDARC only grows (made for 20,000 requests, extended by VSAM while there is room, then OBARCX makes a larger one). Its size does not slow the
    screens, but OBARCX copies all of it. The screens list current requests only: an archived one needs its number.
- **D-035 Customer search (plan 12).** Menu option 4 finds customers by number or by the beginning of the name and lists their accounts, one per line; a line
  number opens the existing account inquiry. Rules and cases: `tests/online/customers.json`.
  - Follows from the approved roles (D-033), no new policy: a teller finds a customer only through an account assigned to him. A customer without one is reported
    like a customer who does not exist. The rights are checked for every account before its customer is read, so the time does not depend on hidden customers;
    it grows with the number of all accounts, which a teller may know.
  - It reads the accounts from the first to the last and stops at 1,000, showing nothing then (2,000 took a teller 3.3 of the 5 seconds KICKS allows,
    because every account is a question to OBAUTH). An index would need another file to keep in step.
  - Customers are read from a copy, CUSTONL, made by OBCUSIN and refreshed by OBDONE. Reading the master directly would let an open session block its restore
    (BKREST). No daily job changes customers. OBVIEW opens the day only when the copy equals the
    master; a customer removed from the master needs OBCUSIN before OBDONE.
- **D-036 Deposits and withdrawals (plan 13).** Menu options 5 and 6 record a request with the type DEP or WDL, the types the batch has had from the start. One
  request record for all types: PN-TYPE uses bytes that were free, and is set when the number is issued. Rules and cases: `tests/online/cash.json`.
  - The batch posting, funds checks, fees and rejections are unchanged; only the extract, its check and the result job know the type.
  - A teller deposits only to assigned accounts, although a transfer may go to any active one. This gives no right that D-033 did not give; widening it is a
    decision for the owner.
  - Requests recorded before are converted once (OBTYPE), so there is one format: the archive first, then PENDING, where OBEXTR refuses while one without a
    type is left. An archive with old requests beside a PENDING without any is not detected; the RUNBOOK says how to look.
- **D-037 History, statements and exceptions online (plan 14).** Menu option 7 shows lines that OBDONE made from the results of the batch day (OBPUB): the posted
  movements, the rejects, the statements of a month end and the exception report. Rules and cases: `tests/online/history.json`.
  - The screen program calculates nothing and reads one key range, so a page costs at most some hundred reads. Lines are published while the view is closed, together
    with status and balances (D-031).
  - The batch reports BKSTM and BKEXC are written to a dataset first and printed from it unchanged. Their lines are wider than a screen: online the sequence number
    and the last 4 characters of the text are left out, in the exception list also the other account, the channel and the text; no amount is.
  - OBVIEW opens the day only when every line that OBPUB made is in the file. At most 60 pages of a list can be read; a longer statement is only complete in print.
  - Who may see an account sees all its posted movements, as on its statement. A rejected request is shown to its owner and to a supervisor (D-033), without
    a known owner only to a supervisor; the exception report to a supervisor.
  - Rejects come from the exception report, not from VALREJ: that file belongs to the next day as soon as that day is validated.
  - History starts with the installation; earlier days are in the batch history (BKHLIST) and in the archive by request number.
- **D-038 Batch status online, day started on the Mac (plan 15).** Menu option 8, for a supervisor, shows the control record that the batch itself uses (SYSCTL) and the
  control record of the online view; the next command follows from both. The reconciliation report is list R of option 7. States and cases: `tests/online/status.json`.
  - No start from the screen: the day needs exclusive use of files that every session holds, also the one that would start it. It would wait for itself. The Mac command
    stays the only way, with its checks (BR-O05, BR-O06, D-031).
  - SYSCTL is a sequential file. KICKS reads it as a queue, once in a session; the record is then kept in temporary storage, one queue per user. Temporary
    storage outlives the session, so the file is always tried first and replaces the kept record. It cannot change meanwhile, because the session holds the file and every job that changes it needs it alone.
  - Reconciled, exceptions and statements are marks of the day in progress; BKCOMIT clears them. For a completed day the screen shows `-`, not NO: no day is completed without them.
- **D-039 QA runs programs only on a snapshot, confined (plan 18).** The commit under review is cloned, one named check runs under the macOS sandbox with a single writable folder,
  and the source is compared before and after. The runner refuses to start when the sandbox does not hold. No container or second user account: the tests need the local
  staging MVS, and the sandbox gives the needed limits with nothing to install. What it does not cover is listed in the RUNBOOK.
- **D-040 The contract of the online bank is a set of played cases (plan 19).** `modernization/online/CONTRACT.md` lists 17 capabilities; eleven cases in `tests/equivalence/v1` hold
  steps and expected answers in words, not screen texts. One runner plays them: today against KICKS through 3270 and the batch jobs, later against a new version through its adapter.
  - Expected answers come from the rules by hand. Playing them on MVS confirms the contract; it is not their source. One assumed peculiarity of MVS was wrong and was removed that way.
  - The user approved plan 19 (contract and cases) on 2026-12-30; the application itself is not approved yet.
  - Only one difference is intended: a new version may show the old day until publishing is finished, where MVS closes the view. No new business rule was decided.
- **D-041 The .NET online bank is one application on top of the batch library (plan 19A).** `modernization/online`: use cases (`App`), web program (`Web`) and a test program (`Driver`);
  the rules stay in `modernization/banking/csharp/semantic`, which became usable as a library without changing its command line.
  - Data is one JSON document, replaced as a whole under a lock. Publishing a day is therefore one step, the only intended difference from MVS (contract). A database would be a new dependency for data of this size.
  - Server-rendered pages without a page framework or packages; the web program listens on the loopback addresses only, and settings from the environment cannot change that.
  - Users are `teller` and `supervisor`; operator commands have no user. The user approved all remaining plans, including the local browser pages, on 2026-12-31.
- **D-042 Users of the .NET bank are chosen, not proven (plan 20).** The sign-in page lists the synthetic users and asks for no password. Only programs on this computer can open the pages, and
  the data is synthetic, so a password would protect nothing of value and would be one more secret. Another account on the same Mac could open them too. The roles are real all the same: every use case checks them, and no page can pass them by.
  With real data or another computer this must be replaced by a real sign-in first.
  - Pages are server-rendered, without script and packages. A restart signs everyone out, because the keys of the cookie are never written down.
  - The workflow cases are played twice: on the use cases, and through the pages as a browser does. Only what a person can read is compared, so a wrong word or field fails a case. Lists and the confirmation page are compared by `webtest.py`.
- **D-043 Evaluation runs get a score and a blind grade besides pass or fail (plan 22).** The first batch could not separate the variants, because every run passed. Two harder tasks without MVS
  (T11, T12) count hidden cases; quality is graded with a versioned rubric by a reader who does not know the variant. Skill use is counted from the tool calls. Trials cost money and need the owner's
  approval each time (evaluation/TRIALS.md).
- **D-044 Blind experiments read an export without comments, in a box with two walls (plan 24).** The comments of the bank state its requirements, so they are removed; line numbers stay. The session is the real
  Claude Code with the tool Read alone, inside a macOS sandbox. Both walls are tested apart, with a scripted stand-in for the model, so the test costs nothing.
  - Running programs is blocked in discovery. The old evaluation harness (D-020) assumes an agent that means no harm; its list of allowed commands is no wall for code that an agent writes.
  - The rules of the bank are public. Claims about discovery need the private variation, of which only a checksum is published.
- **D-045 A paid blind run goes through a relay with its own limits (plan 25).** The box never holds the key. The relay outside it passes on one kind of request for one model, and counts each request with a high estimate until the real
  usage is known. The limits of the session itself are only the second line.
  - Scope, prompt, limits and the checksum of the reference are committed before the run; a run from a changed tree, or beyond the approved number, is refused.
  - A run is recorded as valid or not in form only. Nobody scores it before the rubric is frozen (plan 26), and the raw answer stays private.
- **D-046 A discovery answer is scored against single statements, frozen before the answer is read (plan 26).** Two readers map independently, a third decides. The program only counts; judging meaning stays with readers who give a reason.
  - The list of statements stays private, because it would show which rule was varied. The rubric, the counts and the checksums are public.
  - The rubric is not changed for an answer already read. Its known gaps wait for version 2.

- **D-047 The contract for running a day again (plan 28, approved by the user 2026-12-31 and 2027-01-01).** Seven decisions, OD-01 to OD-07 in evaluation/blind/roles/restart/CONTRACT.md, for a new experimental version only; the rules of the two banks do not change.
  - Writer, author of the expected results and builder get separate folders. The approval is tied to a checksum of obligations and decisions.
  - Rejected: letting a build choose where the contract is silent on confirmations and repeated interest. That was the first version; the review showed both are rules about money.

- **D-048 Evaluation runs with MVS only on staging copies (2027-01-01, plan 29).** `evaluate.py` refuses them on the normal MVS, and `bank.py` no longer lets an evaluation run delete data without `--confirm`.
  - Why: the exception came from before the staging copies existed. A validation started by mistake used it: about ten minutes of test jobs on the normal MVS, batch test data (HERC02.BANK.*) deleted and loaded again, no other data touched.
- **D-049 What counts in an evaluation (plan 29).** A run that did not end by itself fails, whatever code it left. Four variants differ in one thing each, proved with a scripted model. A grade is given for a random number, and the tool opens the key after the last grade. The grader works in a session outside this project.
  - T11 and T12 are version 2. Results of version 1 stay as they are and are not compared with new ones.
- **D-050 The build from the contract alone stays apart (plan 31).** What the experiment built is not installed, not maintained and not published; the source stays in the private folder until the private cases are retired and the owner agrees. Totals of a posting (RS-02, RS-12) were left out of the build, because the form of the cases can not show them.
  - The builder could read and edit files only; compiling and running happened in a second box without network, with the compiler called directly, so that no build script of the builder was ever carried out.
- **D-051 Changed disk tracks are written every second (approved by the owner 2027-01-01).** `cckd dhint=1` in local_conf/tk5_lab.cnf and `FSYNC=1` in local_conf/tk5.parm (TK5's own parameter; set elsewhere, TK5 overwrites it). Originals beside them: `*.orig-20270101`.
  - Measured on staging copy c with ten transfers and a killed Hercules: all ten kept, the last one confirmed 2.3 s before (D-032: those at 5.3 s and 2.3 s were lost). One measurement. Younger than 2.3 s was not tested.
  - Times of three batch cases as before (45, 34 and 111 s against 46, 35 and 111 s). A crash in the batch is recovered as before.
  - `fsync` asks macOS to write the file; whether the drive has it after a power failure was not tested. The pause of 15 s in the archive job stays.
- **D-052 The online bank's files are closed to other users (RAKF; approved by the owner 2027-01-01, first for staging copy b, then for the normal MVS).** Three rules in SYS1.SECURE.CNTL(PROFILES), in sort order after `DATASET *`:
  `DATASET HERC02.OBANK.*`: everybody NONE, group ADMIN ALTER, group STCGROUP ALTER. Written and activated (program RAKFPROF) by a job as HERC01; the old member is kept as PROFOLD.
  - Before: everybody could read the files (rule `DATASET *` READ), also a job without a user, which runs as PROD. Changing them needed ADMIN already.
  - After, on copy b: a job without a user gets S913, or RC 12 from IDCAMS; HERC02 works as before. All online scenarios and one batch day pass.
  - On the normal MVS the old 77 rules were the same as on copy b. Checked there: both access jobs, 9 screens (read-only), the lists of both banks.
  - `datasets.py show` runs as HERC02 since then. The listing of names (`list`) still works without a user.
  - **Limit:** this does not enforce D-033. KICKS runs in the TSO session with the rights of its user, so a teller needs the right to change the files and can use it outside the screens too. Separate teller users would not
    change that, so they were not made.
- **D-053 How ways of working are compared (plan 33, proposed protocol, nothing measured).** Two arms, AI inside the conventional gates (B) and a process built around AI and the owner's decisions (C); same task, owner answers, oracle and definition of done.
  - People without AI (A) are "unavailable" until somebody really does the task. An AI that follows the conventional steps is arm B, never a human baseline.
  - Every value carries how it was obtained: measured, simulated, reported or unavailable. Scripted runs are never compared.
  - Exactly three blocks decide, by a rule written before the first. Fewer handovers in C are its design, not a result.
  - The record of events is part of the definition of done: right answers with a broken way of working are not accepted.
  - This version of the protocol bars measured runs; what a new version must freeze first is listed in it (evaluation/process/PROTOCOL.md).
- **D-054 Plan 33 has a runner and protocol version 2; a paid block stays shut (2027-01-02).** Every role is a fresh session in the closed box of plan 24 and gets everything in its message. A reader session matches questions to the owner's answers; its time is given back to the arm.
  - A slip of form may be repeated once; a wrong answer may not. Of two misreadings that can not be told apart only the wider one is named.
  - `process.py run` refuses while `approved_blocks` in evaluation/process/config.json is 0. Only the owner raises it.
- **D-055 The other instruments of Phase P (plans 34 to 40; nothing measured, nothing in use).**
  - Each plan has its own folder and checksums under evaluation/process/, the scorer and its controls included, so that one plan can not change another unnoticed.
  - Evidence reaches a gate without the agent. An approval holds for one request with exactly these documents, and one document leads to one effect, unless a person who knows of the first allows another.
  - Owner, rights and expected results come from the case, never from what an answer says about them. Whether a skill was read comes from the log.
  - A level of autonomy falls by itself and rises only by a person. The policy of plan 36 is a proposal: the owner has not approved it.
  - Unknown costs stay unknown and are named. No sum of known parts is called a total.
  - A changed way of working needs fresh cases, another judge and the owner. The skill of plan 38 is not installed.
- **D-056 Plan 33, version 3: a harder task, tried for its difficulty before it is compared (2027-01-02).** Block 1 of version 2 was all right in both arms and could not tell them apart; that comparison is closed.
  - The try uses the public task, each arm once, and is judged on both together with a range written down before. It never counts as a result.
  - Sealed variants are made only when the difficulty fits. Every change after a paid run, a try included, is a new version; `freeze` refuses otherwise.
  - Approvals count per version and are 0. Expected results come from a second author who saw the texts and the inputs only.
  - Version 4, same day, chosen by the owner after the try of version 3: more points that are open without a hint. A task now fits only when several such points were left unasked; all can be seen from request and form, so that neither arm is favoured.
- **D-057 Plan 33 is closed without a full comparison (owner, 2027-01-02).** B and C were level in all four pairs, with the same wrong amounts in the harder tasks. Five of six pairs for C had become unlikely, and six more sealed variants cost far more than the runs. Recorded as "no difference shown", not as "equal".
