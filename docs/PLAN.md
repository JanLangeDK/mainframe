# Plan

| Phase | Acceptance criteria | Status |
|---|---|---|
| 1 Discovery | Health, compiler, procs, reader, printers, console, shutdown, s3270, listeners documented from docs + runtime | Done |
| 2 Repository | Structure, CLAUDE.md, README, .gitignore excluding DASD/credentials/results | Done (commit 0117956) |
| 3 Agents | 6 agents; QA without write tools + Bash guard hook | Done; loaded and used in session |
| 4 Automation | All scripts with timeouts/exit codes; lifecycle exercised live | Done — IPL, shutdown, backup, restore (scratch) verified |
| 5 Skills | 12 skills; ipl/shutdown user-invoked only | Done; all script references resolve |
| 6 Payroll | Compiled + run on MVS, hand-derived cases, suite can fail, QA verified | Done — 6 cases, mutants fail |
| 7 Modernization | Byte-identical; CPU vs elapsed separated | Done |
| S Security | No non-loopback listener; verified by lsof after restart | Done — 31/31 loopback |

## Next (needs human input)
1. Approve D-009 (edit SYS1.PARMLIB(STARTSTD) with an authorised job) to stop FTPD/HTTPD start-up abends.

Done 2026-12-29: TK5 default passwords changed (HERC01-04, IBMUSER); HERC02 in Keychain; `tso.py run` live-tested.

# Laboratory plan (approved 2026-12-29)

Starting point: repo clean at 82c3d52; MVS up, loopback only; TK5 passwords changed; .NET 10 and Rust 1.90 installed; Java has no JDK (the /usr/bin/java stub only).
Rule for every phase: written acceptance criteria, evidence under results/, a review by the restricted qa agent, then a local commit. Never proceed past a critical finding.

### Phase A: stabilize (reuse everything, no rebuild)
- Re-run unit tests, the regression suite and status.py; QA confirms that last session's security, lifecycle and acceptance work still holds.
- Trace and fix the intermittent USS "user ID ignored" fault, and identify the D TS,L STARTING entry, before batch work depends on them.
- Accept when: all green and both TSO issues explained.

### Phase B: verify mainframe capabilities
- Probe each capability with a small job: assembler (IFOX00), multi-step JCL with COND, sequential datasets, PDS, VSAM KSDS (IDCAMS), allocation (IEFBR14), SORT/MERGE, packed and binary data, fixed and variable records, EBCDIC/ASCII, utilities (IEBGENER, IEBCOPY, IEBUPDTE, IDCAMS), COBOL CALL subprograms.
- Output: docs/CAPABILITIES.md marking each item verified (with job evidence) or unsupported. Nothing simulated.
- Extend compile.py and submit.py only where a probe needs it; add an assembler skill only if IFOX00 works (it does; not built, no program needed it).
- Scheduling: JES2 has no dependency scheduler; the plan is a deterministic step-and-job chain runner (approval A3).

### Phase C: legacy banking application (COBOL on MVS)
- Write requirements first (docs/banking/REQUIREMENTS.md): customers, current and savings accounts, deposits, withdrawals, transfers, overdraft, interest, rounding rules, statements.
- Datasets: VSAM KSDS customer and account masters (if B confirms VSAM), sequential transaction files and history.
- Programs: separate I/O and business-rule subprograms, shared copybooks.
- Batch chain: validate, sort, post, interest, reconcile, exceptions, statements; control totals at each job.
- Restart: checkpoint dataset plus restart from a failed job; procedure in RUNBOOK.

### Phase D: golden masters
- Expected results derived by hand from REQUIREMENTS, for: normal, boundary, invalid, insufficient funds, duplicates, missing accounts, rounding, reconciliation failure, interrupted run and restart, volume.
- Verified MVS outputs become versioned fixtures only after a separate QA review against the requirements; mismatches fail the run and are never regenerated automatically.

### Phase E: reverse engineering
- Deterministic analyzers for COBOL, copybooks, JCL, datasets and call graphs, writing JSON inventories plus Markdown.
- Each extracted rule carries file:line and is tagged fact / AI interpretation / open question. Extend the existing analyse skill.

### Phase F: modern equivalents (one at a time)
- Order: Python, then C#/.NET 10, then Java (needs a JDK, approval A1), then Rust. All run against the same fixtures through `banktest.py --impl` (contract: modernization/banking/CONTRACT.md, D-019).
- Three strategies kept in separate folders: direct translation, semantic, architectural. Data stays in files.

### Phase G: evaluation framework
- Task catalog (10 tasks, versioned); a runner that records the commit, model id, agent and skill hashes, durations, retries, interventions, QA findings and files changed.
- Token and cost data only when Claude Code reports it; otherwise recorded as "unavailable".
- Isolation: a sandbox export without history per run, checks in a clean copy of the start state (D-020); a shared MVS lock serializes mainframe access (one experiment at a time on MVS).

### Phase H: experiments
- Four orchestration variants (single agent, director, + skills, + QA) on identical tasks from identical starting commits; orchestration overhead counted.
- Reduced by D-021 to two variants (single, director-skills-qa) on four tasks, one run each.

### Phase I: final QA and acceptance; refresh HANDOFF so a new session can resume from the repo alone.

### Decisions needing your approval
- A1: Java is in scope (decided). Install a JDK with `brew install openjdk` (~300 MB) at the start of the Java step in Phase F.
- A2: MVS dataset allocations on WORK volumes; HLQ HERC02.BANK.* (batch user HERC02, approved 2026-12-29; VSAM on TSO001); changes to the system catalog only.
- A3: deterministic batch chain runner in place of a real scheduler.
- A4: D-009 (STARTSTD edit), only if needed.
- A5: running real model and orchestration experiments, which spend AI inference tokens (Phase H).

### Main risks
- Unknown VSAM, assembler and SORT behaviour on TK5 (Phase B decides).
- Experiments cannot run in parallel, because there is only one MVS.
- COBOL-68 limits (no scope terminators, no EVALUATE) make the code hard to read.
- Token and cost data may be unavailable.

### Status
- Phase A: done (QA PASS WITH FINDINGS, findings closed). Approvals A1-A3 given (D-012..D-014).
- Phase B: done (QA PASS WITH FINDINGS, findings closed; probes 11/11 twice).
- Phase C: accepted after QA (two reviews, PASS WITH FINDINGS, no open critical/high/medium). banktest 10/10;
  docs/banking/ARCHITECTURE.md; restart via backup + end-of-day commit and guards (D-016, D-017) instead of a
  checkpoint dataset. Open low findings: see docs/HANDOFF.md.
- Phase D: accepted 2026-12-29. Golden masters for all 10 banking cases in tests/golden/ (137 jobs, 102 reports,
  D-018), QA review docs/qa/phase-d-golden-review.md (ACCEPT all, no high/medium); banktest 10/10 with GOLDEN match
  (results/banktest/20261229-121043.json).
- Phase E: accepted 2026-12-29 after two QA rounds (PASS WITH FINDINGS; round-2 medium N1/N2/M5 and lows fixed in
  9b58841). `uv run scripts/analyse.py --check`; analysis/banking/README.md; every requirement traced.
- Phase F: six implementations, each 10/10 cases with golden match: python-direct, python-semantic,
  python-architectural, csharp-semantic, java-semantic, rust-semantic (`uv run scripts/modcompare.py`;
  modernization/banking/README.md for trade-offs and risks). Accepted 2026-12-29 after QA (PASS WITH FINDINGS,
  docs/qa/phase-f-review.md; M1 dirty stamp and M2 EBCDIC collation case fixed, golden 11/11).
- Phase G: framework built (evaluation/README.md). QA round 1 and 2 FAIL (reachable task data, editable harness,
  open allowlist), round 3 and re-check PASS WITH FINDINGS (false violations, infrastructure failures scored as results, MVS
  checks depending on the agent's load modules); all fixed except M4, which only a real run can settle. Details: HANDOFF, JOURNAL.
  M4 settled by the Phase H runs.
- Phase H: scope D-021 done, 8 of 8 runs passed (evaluation/RESULTS.md).
- Online pilot (D-022): KICKS 1.5.0 proof of concept finished 2026-12-29, QA PASS WITH FINDINGS (docs/qa/online-pilot-review.md).
  The complete interactive application is not started; it needs a decision.
- Phase I: final QA PASS WITH FINDINGS, nothing critical or high; findings fixed or listed in HANDOFF. New case
  tests/banking/fee_days (fee on two dates, debit half-cent tie) closes the two test gaps it confirmed.
