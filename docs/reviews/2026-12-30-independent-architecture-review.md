# Mainframe laboratory — Independent architecture and implementation review

| Review metadata | Value |
|---|---|
| Repository | [JanLangeDK/mainframe](https://github.com/JanLangeDK/mainframe) |
| Reviewed branch | `main` |
| Reviewed commit | [b8331037bf8f4e10473ee2a1bc016be8ea0d1359](https://github.com/JanLangeDK/mainframe/commit/b3f20fb94806775ad57b1fffd823af9812e27613) |
| Review date | 2026-12-30 |
| Reviewer | ChatGPT, independent external repository review |
| Scope | Architecture, implementation, testing, QA, operations, modernization, and AI engineering evaluation |
| Tracked files at reviewed commit | 608 |
| Overall assessment | **Pass with findings — suitable as a laboratory and pilot, not production banking** |

This document records the independent read-only review presented to Jan Lange on 30 December 2026. The review was performed against the commit above, not against the live mainframe. Publication of this report is a subsequent documentation-only change authorized by the repository owner. Source links are pinned to the reviewed commit wherever practical through relative links in this file and the commit reference above; relative links on other branches will naturally follow those branches.

## 1. Executive summary

The project has progressed considerably beyond the original ambition of running COBOL on an Apple Silicon Mac. It is now a substantial AI-driven mainframe development and modernization laboratory, including a native interactive banking pilot, six modern batch implementations, reverse-engineering tools, and a framework for evaluating AI engineering methodologies.

Recommendations:

1. Adopt KICKS as the interactive banking platform for the laboratory.
2. Correct the remaining batch transaction integrity issues before significantly expanding the application.
3. Establish a reliable, restorable baseline containing the installed KICKS environment.
4. Develop the complete demonstrable banking application.
5. Continue using the project to evaluate AI agents, modernization strategies, and engineering governance.

Do not rebuild the architecture or introduce additional infrastructure at this stage. Preserve the existing native macOS setup and its tested operational tooling.

## 2. Current implementation status

### Repository inventory

| Component | Count |
|---|---:|
| Banking batch COBOL programs | 21 |
| Online COBOL programs | 8 |
| Banking JCL definitions | 17 (13 batch, 4 online) |
| BMS maps | 4 |
| Modern banking implementations | 6 across 4 languages |
| Claude Code agents | 6 |
| Claude Code skills | 12 |
| Golden-master banking case directories | 12 |
| Unit-test modules | 13 |
| Committed online screen captures | 7 |

### Recorded validation results

| Suite | Reported result |
|---|---:|
| Online banking checks | 104/104 |
| MVS banking regression | 12/12 |
| Payroll regression | 6/6 |
| Offline unit tests | 99/99 |
| Modern implementations (12 cases × 6) | 72/72 |
| AI engineering experiments | 8/8 |

These results are recorded in repository documentation; they were **not independently re-executed during this review**. Some were captured at earlier commits. In particular, the handoff reports the final online run at 1f9c598 and the banking and payroll regression runs at 6cc7490; it states that core batch code did not change subsequently. The raw local results files were not available to the reviewer.

Evidence: [Handoff](../HANDOFF.md), [Project plan](../PLAN.md), [Online pilot results](../online/POC.md), [Modernization report](../../modernization/banking/README.md), [Evaluation results](../../evaluation/RESULTS.md).

## 3. Overall architecture

The separation between AI orchestration, deterministic automation and mainframe execution is one of the strongest aspects of the solution.

```mermaid
flowchart TD
    AI["Claude Code development factory: Director, specialists, skills, QA"] --> TOOLS["Deterministic Python automation: JCL / JES2 / s3270 / validation / evidence"]
    TOOLS --> K["KICKS 1.5.0 — BMS and interactive COBOL"]
    TOOLS --> J["JES2 / JCL — batch COBOL"]
    subgraph MVS["Hercules / MVS TK5"]
        K --> O["Online VSAM: pending requests and account copy"]
        O --> J
        J --> B["Banking datasets: VSAM, GDG, history"]
        B -->|Refresh posted account copy| O
        B --> G["Golden-master reference outputs"]
    end
    G --> MOD["Modernization: Python direct / semantic / architectural, C#, Java, Rust"]
    MOD -->|Equivalence verification| G
```

The implementation uses a local Hercules instance, MVS TK5, historical COBOL toolchains, a card-reader connection for submitting JCL, printer files for capturing results, s3270 for terminal automation, tmux for console access, and Python for deterministic orchestration. The MVS installation and virtual disks remain outside the source repository.

| Area | Assessment |
|---|---|
| Separation of responsibilities | Strong |
| Mainframe authenticity | Strong |
| Deterministic execution | Strong |
| Business rule separation | Strong |
| Automated testing | Strong |
| Transaction recovery | Needs improvement |
| Operational reproducibility | Needs improvement |
| Application-level authorization | Missing |

Using standard Claude Code rather than replicating the Ubuntu-based Claude-ops environment was sensible: it avoids unnecessary infrastructure while preserving the Director pattern.

Evidence: [Architecture](../ARCHITECTURE.md), [CLAUDE.md](../../CLAUDE.md), [Banking architecture](../banking/ARCHITECTURE.md).

## 4. Legacy COBOL banking system

The implementation is a genuine batch banking application, not simply a COBOL programming demonstration.

| Functionality | Status |
|---|---|
| Customer master records | Implemented |
| Current and savings accounts | Implemented |
| Deposits and withdrawals | Implemented in batch |
| Account-to-account transfers | Implemented |
| Overdraft limits and fees | Implemented |
| Duplicate transaction detection | Implemented |
| Daily interest accrual | Implemented |
| Monthly interest capitalization | Implemented |
| End-of-day processing | Implemented |
| Exception reporting | Implemented |
| Monthly statements | Implemented |
| Financial reconciliation | Implemented, with limitations |
| Batch restart and recovery | Implemented, with limitations |
| Customer and account creation after initial loading | Not implemented |

### Daily banking workflow

| Job | Purpose |
|---|---|
| BKVAL | Validate, sort and identify duplicate transactions |
| BKBKUP | Create backups and open the business day |
| BKPOST | Process financial transactions |
| BKINT | Calculate interest |
| BKREC | Verify balances and control totals |
| BKSTM | Generate monthly statements when applicable |
| BKEXC | Report rejected transactions |
| BKCOMIT | Commit history and close the business day |

The documented restart procedure restores the backup for the open business day and resumes from posting. The scheduler stops at unacceptable return codes. History is committed only at the end of the daily chain, with documented limitations around interrupted SYSCTL updates.

Small, rule-specific COBOL subprograms — BKPRULE (posting), BKIRULE (interest), BKVRULE (validation), BKORULE (operations), BKRRULE (reconciliation) and BKPFEE (fees) — help separate I/O from business decisions. Together with copybooks, this separation makes the system significantly easier to analyze and modernize than a single large procedural program.

Evidence: [Banking architecture](../banking/ARCHITECTURE.md), [Business requirements](../banking/REQUIREMENTS.md), [COBOL source](../../banking/cobol/), [JCL source](../../banking/jcl/).

## 5. KICKS and the interactive banking application

**Proof of concept completed.** The repository records successful installation of KICKS 1.5.0 on TK5 Update 6, including four BMS maps, eight COBOL programs, installation automation, dedicated VSAM datasets and a CLIST for launching the application. The pilot has separate `HERC02.OBANK.*` datasets and reuses the core batch load library.

### Actual banking application screens

The following are committed terminal captures, not generated mockups.

| Screen | Evidence |
|---|---|
| Main menu | [1-menu.png](../online/screens/1-menu.png) |
| Account inquiry | [2-account-inquiry.png](../online/screens/2-account-inquiry.png) |
| Transfer request | [3-transfer-request.png](../online/screens/3-transfer-request.png) |
| Transfer recorded | [4-transfer-recorded.png](../online/screens/4-transfer-recorded.png) |
| Transfer refused | [5-transfer-refused.png](../online/screens/5-transfer-refused.png) |
| Pending transaction | [6-pending-shown.png](../online/screens/6-pending-shown.png) |
| Rejected by batch | [7-rejected-by-batch.png](../online/screens/7-rejected-by-batch.png) |

![Committed main menu screen](../online/screens/1-menu.png)

![Committed account inquiry screen](../online/screens/2-account-inquiry.png)

### Strengths

- Separate online pilot datasets under `HERC02.OBANK.*`.
- Reuse of the existing batch COBOL load library.
- Unique, persistent transfer request identifiers.
- Duplicate submission handling, including checking whether repeated request content matches.
- Recovery workflow after losing the terminal connection during submission.
- Distinction between posted balances and pending transfers.
- Recorded concurrent testing using HERC01 and HERC02.
- Injected transaction failures using the KICKS debugger.
- No direct debit or credit from the interactive application.
- KICKS distribution held outside Git, with source, checksums and licensing conditions documented in the installation runbook.

The application records a transfer as a single pending record. Batch validates and posts it, and the completed-day status and online account copy are refreshed afterward. This is appropriate for KICKS, which does not provide full rollback, journaling or backout.

The actual source uses `EXEC KICKS` and `KIKRESP`, rather than strictly portable `EXEC CICS` source. The architecture is CICS-style; migration to IBM CICS still requires adaptation.

Evidence: [OBXFR.cbl](../../banking/online/cobol/OBXFR.cbl#L247-L276), [Online pilot scope and acceptance](../online/POC.md), [KICKS installation](../online/INSTALL.md), [Pending record layout](../../banking/online/copybooks/PENDREC.cpy).

### Manual demonstration

With MVS running, from a Mac terminal:

```bash
c3270 127.0.0.1:3270
```

Log in as HERC02 and navigate to the TSO READY prompt. Enter:

```text
EXEC 'HERC02.OBANK.CLIST(OBANK)'
```

The banking menu should appear. Use the existing [demonstration runbook](../online/DEMO.md) for the account inquiry, transfer, pending status, batch posting and updated balances sequence. The runbook's reset operation deletes previous pilot requests; do not reset without approval.

**Recommendation: retain KICKS.** There is no architectural reason to switch to INTERCOMM or MAP3270 for the intended laboratory demonstration. This recommendation is conditional on the pilot's known limitations and the recovery hardening below.

## 6. Important outstanding findings

Severity denotes the reviewer's priorities for expanding the laboratory, not necessarily the severity used in earlier QA reports. Findings identified from code reading are not represented as newly reproduced runtime defects.

### F01 — High: Individual posting jobs can cause duplicate financial transactions

Running BKPOST twice directly can apply a transfer twice. BKPOST recreates work history and posting control outputs but does not restore the original account balances first or independently refuse repeated posting. Aggregate balance reconciliation can still succeed because one account is debited and another credited.

This is existing QA finding R3-2, confirmed by static source inspection. It has not been independently reproduced on MVS by this reviewer.

**Recommendation:** persist and enforce posting state for each business day on MVS; refuse repeated direct posting unless a verified restore/restart has taken place. Reconcile by transaction identifier and account movement, not only aggregate balances and totals. Add negative tests that submit individual jobs in the wrong order or twice.

Evidence: [BKPOST JCL](../../banking/jcl/BKPOST.jcl), [BKPOST COBOL](../../banking/cobol/BKPOST.cbl), [Reconciliation rules](../../banking/cobol/BKRRULE.cbl), [QA findings](../qa/online-pilot-review.md).

### F02 — High: Bank commit relies too heavily on the external scheduler

BKCOMIT checks the business date and open-day state but does not itself enforce successful posting, interest processing and reconciliation. The Python daily chain provides these safeguards; manual JCL submissions can bypass them.

**Recommendation:** persistent business-day and job-phase controls enforced on MVS itself. The commit must verify the right day's completed phases and required reconciliation results before accepting history and closing the day. Do not rely solely on scheduler sequencing. Include wrong-date, missing-phase, failed-reconciliation and direct-job tests.

Evidence: [BKCOMIT JCL](../../banking/jcl/BKCOMIT.jcl), [BKCTL](../../banking/cobol/BKCTL.cbl), [BKCOMIT COBOL](../../banking/cobol/BKCOMIT.cbl), [Scheduler](../../scripts/mflib/chain.py).

### F03 — Medium: Recovery of the online-to-batch boundary is incomplete

Extraction changes pending records to extracted status. After batch completion, OBDONE updates request status and refreshes the account copy in separate steps. Failure between these steps could temporarily expose an inconsistent status and balance view. Several interruption scenarios remain untested.

**Recommendation:** establish a recoverable, observable extraction/posting/refresh lifecycle. Test abends inside OBEXTR and OBSTAT, interrupted refresh, restart after partial completion, forced TSO cancellation, MVS crash and capacity exhaustion. Expose a stale/refresh-in-progress indication or close the online application until a coherent snapshot is available.

Evidence: [OBEXTR](../../banking/online/cobol/OBEXTR.cbl), [OBSTAT](../../banking/online/cobol/OBSTAT.cbl), [OBDONE](../../banking/online/jcl/OBDONE.jcl), [Pilot limitations](../online/POC.md).

### F04 — Medium: Application authorization is missing

A TSO user who can start the banking application can request a transfer from any account. Request IDs are sequential, and recovery of a previously issued ID is not tied to its original owner. This is acceptable for the isolated synthetic pilot but not for a realistic multi-user banking application.

**Recommendation:** bind request recovery to authorized users/roles, restrict permitted account operations, verify authorization server-side and retain an auditable user identity and transaction history. Keep TSO authentication distinct from banking authorization.

Evidence: [OBXFR](../../banking/online/cobol/OBXFR.cbl#L102-L152), [Pilot limitations](../online/POC.md).

### F05 — Medium: No verified post-KICKS recovery baseline

The handoff states that there is no backup containing the installed KICKS environment. Restoration of the pre-installation backup has also not been rehearsed.

**Recommendation:** with operator approval, take a complete cold backup of the current hardened installation and verify it by restoring to an isolated location and exercising a documented startup and representative banking scenario. Use distinct ports/disks and do not overwrite the working system during a rehearsal.

Evidence: [Handoff](../HANDOFF.md), [Backup implementation](../../scripts/backup.py), [Installation guide](../online/INSTALL.md).

### F06 — Medium: Destructive reset requires stronger protection

`obank.py reset` deletes and recreates pilot data but its CLI does not require an explicit confirmation flag.

**Recommendation:** require explicit confirmation for destructive resets and separate the demonstration-data lifecycle from persistent application data. Mark test and demonstration datasets clearly and never silently reset user data.

Evidence: [obank.py](../../scripts/obank.py#L164-L200), [OBINIT JCL](../../banking/online/jcl/OBINIT.jcl).

### F07 — Medium: Job timeouts can leave queued work behind

When host automation times out, it releases its serialization lock. The corresponding JES2 job can remain queued and execute later.

**Recommendation:** persist in-flight job identifiers and uncertain submission/completion outcomes. Require resolution of queued or running work before retrying a mutating operation; do not mistake a host timeout for an MVS cancellation. Add tests for ambiguous submission and completion where practical.

Evidence: [Job submission implementation](../../scripts/mflib/jobs.py#L84-L109), [Demo runbook](../online/DEMO.md).

### Why F01 matters — arithmetic illustration

Assume a transfer of 100.00 from account A (1,500.00) to account B (25,000.00).

| | Correct posting | Duplicate posting |
|---|---:|---:|
| Account A closing balance | 1,400.00 | 1,300.00 |
| Account B closing balance | 25,100.00 | 25,200.00 |
| Intended transfer | 100.00 | 100.00 |
| Actual amount transferred | 100.00 | 200.00 |
| Combined balance | 26,500.00 | 26,500.00 |
| Aggregate balance check | PASS | PASS |
| Correct transaction processing | PASS | FAIL |

This is an explanatory example, not a new job execution. Aggregate reconciliation alone cannot detect two equal and opposite erroneous account movements. Address F01 and F02 before adding further financial transaction types.

## 7. Scalability and performance

Account inquiry currently browses the entire pending-request file. Repository documentation reports the following manual measurements:

| Requests retained | Inquiry time |
|---:|---:|
| 3,000 | 0.2 s |
| 12,000 | 0.8 s |
| 30,000 | 1.8 s |

The documented KICKS task limit is five seconds. The anticipated failure point of approximately 80,000 requests is an extrapolation, not a measured threshold. Raw timing evidence was not saved.

Current demonstration performance is sufficient. For a more realistic banking application, implement an account-oriented transaction index, archiving or separation of completed requests, bounded transaction-history queries, larger repeatable multi-user tests, and persistent benchmark evidence.

Prefer investigating native VSAM indexing capabilities rather than adding an external database solely to solve this laboratory issue.

Evidence: [OBINQ](../../banking/online/cobol/OBINQ.cbl), [Online pilot performance limits](../online/POC.md).

## 8. QA and testing architecture

This is arguably the strongest part of the project.

### Golden-master methodology

1. Written banking business requirements.
2. Independently calculated expected results.
3. Actual COBOL execution on MVS.
4. Independent QA review.
5. Versioned golden-master fixtures and manifests.
6. Functional comparison with every modern implementation.

The repository contains 12 golden-master case directories, report files, originating commit references, JES2 identifiers and checksums. The acceptance implementation refuses to overwrite an existing golden master automatically. The comparison normalizes trailing spaces because the printer emulation does not preserve them; claims of exact equivalence apply only to the observable normalized reports.

Evidence: [Golden-master implementation](../../scripts/mflib/golden.py), [Golden test fixtures](../../tests/golden/), [Phase D golden QA](../qa/phase-d-golden-review.md), [Modern QA](../qa/phase-f-review.md), [Online QA](../qa/online-pilot-review.md).

### Remaining testing gaps

| Test area | Assessment |
|---|---|
| Normal business processing | Strong |
| Financial rounding | Strong |
| EBCDIC collation | Covered |
| Invalid transactions | Covered |
| Batch disk-space failure and restart | Covered |
| Two concurrent online users | Covered |
| Failure immediately before and after transfer write | Covered |
| Forced TSO cancellation | Not verified |
| MVS crash during online processing | Not verified |
| Failure during online extraction or refresh | Not verified |
| Pending dataset capacity exhaustion | Not verified |
| Clean installation and restoration | Not verified |

Other documented gaps include nonnumeric dates, zero inputs, February month-end, missing customers, negative history generation selectors, skipped business dates, and some incomplete guard/report checks. The online hand-derived expected results are documented in [tests/online/EXPECTED.md](../../tests/online/EXPECTED.md).

Replace the use of `float` in the online balance test assertions with Decimal or integer cents, consistent with the exact monetary arithmetic of banking implementations. See [onlinetest.py](../../scripts/onlinetest.py#L137-L149).

### Evidence accessibility

Most raw execution logs, timing records and test-run JSON files remain on the Mac under the ignored `results/` directory. Future reviews through GitHub should have a small, sanitized release-evidence manifest containing the source commit SHA, test case identifiers/outcomes, mainframe job identifiers and return codes, environment versions, evidence checksums, QA verdict and open findings.

Do not commit passwords, unsanitized job listings, DASD files or large volumes of raw execution output.

## 9. Modernization readiness

The project is unusually well positioned for modernization experiments.

| Language | Strategy | Recorded cases passed |
|---|---|---:|
| Python | Direct translation | 12/12 |
| Python | Semantic modernization | 12/12 |
| Python | Architectural modernization | 12/12 |
| C# / .NET | Semantic modernization | 12/12 |
| Java | Semantic modernization | 12/12 |
| Rust | Semantic modernization | 12/12 |

### Strategies

- **Direct translation:** preserves legacy program structure, record layouts, dataset behavior and step organization closely. High traceability, but carries the original design forward.
- **Semantic modernization:** reimplements extracted business rules using idiomatic modern language constructs and exact arithmetic, while preserving externally observable behavior.
- **Architectural modernization:** redesigns the system and separates domain, application, persistence and reporting. Better structural flexibility, but potentially different failure behavior.

A particularly valuable discovery is that passing golden-master tests does not establish identical behavior in every situation. An interrupted COBOL posting job can leave some account records updated, while the architectural Python version can discard a job's changes using a unit of work. Both are designed to reach the same final state after recovery, but intermediate states differ.

Other documented differences include numeric overflow, fixed-width counters, missing datasets, error return codes, calendar handling, EBCDIC sorting and partial failure semantics. The C#, Java and Rust semantic versions also share much of their approach with Python semantic, so common misunderstandings can propagate; independent legacy golden masters mitigate, but do not eliminate, that risk.

Evidence: [Modernization architecture and comparison](../../modernization/banking/README.md), [Behavior contract](../../modernization/banking/CONTRACT.md), [Phase F QA](../qa/phase-f-review.md).

The next modernization opportunity is the online banking layer itself. The six current implementations reproduce the batch system, not the complete KICKS application. Once the online application stabilizes, a modern C# banking application with a browser interface could be compared against the mainframe using complete customer workflows. That is a later recommendation, not an instruction to introduce new infrastructure now.

## 10. Legacy reverse engineering

The repository contains reusable reverse-engineering tools that generate machine-readable inventories and human-readable documentation covering COBOL structure, copybooks, program calls, JCL dependencies, datasets, business rules with source locations, technical risks, AI interpretations and unresolved questions.

| Artifact | Purpose |
|---|---|
| [inventory.json](../../analysis/banking/inventory.json) | Structured technical inventory |
| [rules.json](../../analysis/banking/rules.json) | Extracted business rules |
| [risks.json](../../analysis/banking/risks.json) | Technical risks with source references |
| [interpretations.json](../../analysis/banking/interpretations.json) | Interpretations separated from verified facts |
| [Human-readable inventory](../../analysis/banking/README.md) | Consolidated analysis |

The approach is particularly valuable because interpretations are distinguished from verified facts. The analyzer could eventually be used independently of the banking demonstration on other COBOL and JCL applications. Check coverage and parser limitations when applying it to unfamiliar dialects or application structures.

## 11. Claude Code agents and skills

Six project-level agents implement the Director pattern.

| Agent | Responsibility |
|---|---|
| Director | Planning, delegation, governance |
| Mainframe engineer | Hercules, MVS, JCL operations |
| COBOL developer | Legacy application development |
| Automation engineer | Deterministic tooling and tests |
| Modernization engineer | Analysis and modern implementations |
| QA | Independent verification |

The 12 skills provide a reusable operational interface: mainframe-status, ipl, shutdown, tso, datasets, submit, compile, spool, test, analyse, modernize, compare. Operational instructions call tested scripts rather than asking AI to rediscover correct commands every time.

### Governance findings

The Director requires evidence before declaring work complete, and the QA agent is restricted through tool permissions and a Bash guard. However, the Bash guard is a regular-expression-based command filter. It allows certain Python programs and test runners to execute code that can, in principle, modify files. It is not a robust operating-system-level read-only boundary.

Distinguish between independent review (QA does not edit implementation code), controlled verification (tests can create evidence and change isolated test data) and enforced isolation (the execution environment prevents unintended access or modification). For high-assurance QA, use an isolated source snapshot and a narrowly controlled verification runner.

Evidence: [Director agent](../../.claude/agents/director.md), [QA agent](../../.claude/agents/qa.md), [QA guard implementation](../../.claude/hooks/qa_bash_guard.py), [Skills](../../.claude/skills/).

After acceptance of the online application, add dedicated skills such as `/bank-status`, `/bank-demo`, `/bank-test`, and `/bank-day`. Wrap the existing automation, rather than introducing a separate framework.

## 12. AI engineering evaluation — an important result

The initial controlled experiment compared a single agent against a Director with specialist agents and QA across four identical engineering tasks. Both configurations passed all four tasks.

| Metric | Single agent | Director + team + QA | Team/single ratio |
|---|---:|---:|---:|
| Scored tasks passed | 4/4 | 4/4 | Same |
| Estimated cost | $1.08 | $4.06 | 3.8× |
| Output tokens | 23,252 | 135,872 | 5.8× |
| API time | 164 s | 903 s | 5.5× |
| Tool calls | 76 | 317 | 4.2× |
| Summed agent elapsed time | 719 s | 1,489 s | 2.1× |

The cost figures are Claude Code estimates, not actual invoiced amounts. The summed eight-run estimate is $5.14, excluding a $0.35 failed harness pilot. There was one run per task and configuration. Elapsed timings were affected by shared resources and MVS wait times.

The Director configuration produced the same scored functional results at approximately 3.8 times the estimated cost. However, the team identified additional quality issues that were not detected by automated scoring, including gaps in rounding and overdraft-fee testing. Subsequent fee-days testing closed two of those gaps.

Most importantly, **none of the team runs actually invoked a skill**. This experiment measures the tested director/subagent/QA configuration and does not establish the benefits or costs of skill use, nor isolate the effects of individual orchestration components.

Do not conclude that the single-agent approach is superior. The sample is too small, the tasks are insufficiently discriminating on scored correctness, and the additional quality findings were not quantified.

### Recommended complexity-adaptive methodology

| Task complexity | Suggested orchestration |
|---|---|
| Straightforward code change | Single agent |
| Known operational procedure | Single agent + tested skill |
| Complex architectural change | Director + specialists |
| Critical financial logic change | Developer + independent QA |
| Cross-system modernization | Director + specialists + QA |

The evaluation harness uses fresh check trees, versioned tasks, oracle solutions, negative controls and commit-based isolation. This is a credible foundation. It explicitly assumes non-adversarial agents, however, so its sandbox is not a complete security boundary. Agent-written code executed through an allowlisted runner can still perform unintended actions.

Next steps: multiple trials per cell, harder and more discriminating tasks, graded evidence quality and unscored finding capture, explicit skill-usage measurement, controlled variants separating delegation from QA, and isolated runs with comparable timing conditions.

Evidence: [Evaluation results](../../evaluation/RESULTS.md), [Evaluation framework and threat model](../../evaluation/README.md), [Agent execution configuration](../../scripts/mflib/evalagent.py), [Check-tree implementation](../../scripts/mflib/evaltree.py).

## 13. Security and operational readiness

The architecture documents loopback-only Hercules listeners, disabled HTTP management exposure, disabled Hercules TCP/IP extension, macOS Keychain authentication, virtual disks separated from Git, serialized submission, human approval for disruptive operations and local-only mainframe execution. These are sensible controls for a Mac-based laboratory.

Additional recommendations:

1. Make the listener audit fail closed if `lsof` fails rather than treating an empty result as evidence of no exposure. Inspect both exit status and output; distinguish failure to inspect from a successful empty result. [status.py](../../scripts/status.py)
2. Add explicit secret redaction as defense in depth before storing job evidence; existing submission code relies on JES2 blanking job-card passwords. [jobs.py](../../scripts/mflib/jobs.py)
3. Rehearse restoration of a verified post-KICKS backup (F05).
4. Preserve versioned, sanitized templates for the hardening configuration, which currently lives outside Git.
5. Introduce lightweight CI for offline Python tests, static checks and golden-master integrity. No GitHub Actions workflow files were present in the reviewed tree.
6. Keep application-level authorization separate from TSO authentication (F04).
7. Ensure terminal and job action timeouts are bounded at the process boundary; the terminal driver's blocking read deserves specific verification. [terminal.py](../../scripts/mflib/terminal.py)

A private repository does not alone prevent accidental exposure of credentials or sensitive execution evidence.

The live security posture, Keychain entries, local config and restoration process were not independently verified in this review.

## 14. Recommended roadmap

These phases are proposals from this review, not changes to the existing plan or authorization for implementation.

| Phase | Goal | Content |
|---|---|---|
| Completed | Mainframe development laboratory | COBOL, JCL, VSAM, testing, modernization, evaluation and KICKS pilot |
| **J — next** | Banking integrity and recovery | Fix duplicate posting, enforce business-day state transitions, strengthen reconciliation, test recovery boundaries, protect resets and create a recoverable KICKS baseline |
| K | Complete interactive banking application | Customer search/details, account details, deposits, withdrawals, transfers, history, statements, batch status and reconciliation screens; add operator authorization |
| L | Professional demonstration environment | Repeatable scenarios, controlled demo resets, navigation, operator roles, application documentation and captured terminal evidence |
| M | Full-stack banking modernization | Modern application interface, transaction services and persistence, with behavioral comparison to the mainframe |
| N | Advanced AI engineering evaluation | Harder tasks, multiple trials, actual skill usage, quality scoring and comparisons between models and orchestration patterns |

### Recommended Phase J acceptance gate

- MVS itself refuses a repeated BKPOST or unsafe job sequence, including direct JCL invocation.
- Commit refuses missing/failed phases and failed reconciliation.
- Per-account and per-transaction reconciliation catches compensating errors.
- Interruptions across extraction, posting, commit, status update and refresh are recoverable or fail closed with a documented operator procedure.
- Ambiguous JES2 outcomes cannot trigger an unsafe retry.
- Resets require explicit authorization; no unrelated datasets are overwritten.
- A post-KICKS backup is verified and restoration rehearsed in isolation.
- Legacy, payroll, modern and online regression evidence is captured against the resulting commit. Any intentionally changed business behavior is independently reviewed before golden masters are replaced.
- Independent QA confirms acceptance and records any residual risks.

Some existing golden cases intentionally exercise unsafe direct job sequences. If behavior is changed to reject such sequences, record the change in requirements/contract and review the revised expected outcomes independently; never regenerate golden masters merely to silence a failing test.

### What not to do yet

Do not install INTERCOMM, replace KICKS, introduce Kubernetes, move to a cloud environment, introduce microservices, create another agent orchestration framework or add more modern programming languages merely to expand scope. There is already enough technology to conduct meaningful modernization experiments. Prioritize completeness, integrity and demonstrability.

## 15. Final assessment

| Intended use | Readiness |
|---|---|
| Mainframe education | Ready |
| COBOL and JCL development | Ready |
| Interactive banking demonstration | Pilot ready |
| Batch modernization experiments | Ready |
| AI agent engineering experiments | Ready |
| Complete banking demonstration | Further development |
| Production banking use | Not suitable |

The overall assessment is very positive. Authentic mainframe execution, deterministic engineering tools, independently derived financial tests, modern equivalents and controlled AI experiments give this project considerably more value than a standalone COBOL simulator.

The immediate recommendation is to authorize Claude Code to undertake **Phase J — Banking integrity and recovery** as a separate task, then review the results before commissioning the complete interactive banking application. Phase J is a proposed next phase, not yet approved by this review.

## Review scope and limitations

The reviewer inspected the repository tree, selected implementation files, architecture documentation, QA reports, golden-master fixtures and evaluation results. This was not an exhaustive line-by-line audit of all 608 tracked files. The reviewer did not independently rerun the tests, inspect the live Mac environment, verify local execution logs not committed to Git, or reproduce individual defects on MVS. Findings are based on static source inspection and the repository's recorded evidence; unresolved runtime questions require controlled local verification.

The roadmap and finding priorities are independent recommendations. No repository files, branches, commits or issues were created or modified during the original read-only review. The only subsequent change authorized for this publication is this report in a new documentation directory.
