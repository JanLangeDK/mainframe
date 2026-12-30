# 00 — Numbered improvement plans: execution guide and index

**Created:** 2026-12-30  
**Repository:** JanLangeDK/mainframe  
**Baseline review:** [2026-12-30 independent architecture and implementation review](2026-12-30-independent-architecture-review.md) (reviewed commit b8331037bf8f4e10473ee2a1bc016be8ea0d1359).  
**Plan status:** Proposed backlog, not implementation approval. All 23 plans are initially not started.

## Purpose

Deliver the review's recommendations in small, independently accepted, demonstrable slices. Each numbered plan is intended to be achievable in one bounded Claude Code working session/day, subject to the actual allowance remaining. After every accepted plan, the native MVS/KICKS banking system must work and be demonstrable on the Mac; the last accepted baseline remains available if a plan fails.

The scope is limited to the independent review's recommended phases J–N. No Kubernetes, cloud hosting, Docker, microservices, new external databases, new languages, additional transaction monitors, new agent framework, or other speculative infrastructure. Do not reopen CICS/INTERCOMM feasibility. Existing customer/account creation after initial load was identified as missing but not proposed in the reviewed Phase K roadmap; it is not added here. The approved future C# comparison is local only, after the banking demo is accepted, and is not required for Phase J–L completion.

## Execution order and budget

| Plan | Phase | Work package | Dependencies | Target generated tokens* |
|---|---|---|---|---|
| [01](01-recoverable-kicks-baseline.md) | J | Recoverable KICKS baseline | Existing accepted KICKS pilot; no later plan. | 6–9k |
| [02](02-safe-reset-and-local-security.md) | J | Safe reset and local security checks | 01 | 6–9k |
| [03](03-jes2-uncertain-job-outcomes.md) | J | JES2 uncertain job outcomes and bounded terminal actions | 02 | 8–12k |
| [04](04-posting-phase-guard.md) | J | On-MVS posting guard and safe restart | 03 | 10–14k |
| [05](05-commit-and-job-phase-gates.md) | J | Business-day phase and commit gates | 04 | 10–14k |
| [06](06-account-and-transaction-reconciliation.md) | J | Account- and transaction-level reconciliation | 05 | 10–14k |
| [07](07-recoverable-online-extraction.md) | J | Recoverable online extraction | 06 | 8–11k |
| [08](08-coherent-posting-status-refresh.md) | J | Coherent online status and balance refresh | 07 | 8–12k |
| [09](09-operational-failure-and-recovery-tests.md) | J | Operational crash, capacity and recovery acceptance | 08 | 8–12k |
| [10](10-online-authorization.md) | K | Online roles, authorization and request ownership | 09 | 8–12k |
| [11](11-bounded-inquiry-and-request-history.md) | K | Bounded inquiry and request history scalability | 10 | 8–12k |
| [12](12-customer-and-account-inquiry.md) | K | Customer search and account navigation | 11 | 7–10k |
| [13](13-deposit-and-withdrawal-request-capture.md) | K | Interactive deposits and withdrawals | 12 | 9–13k |
| [14](14-transaction-history-and-statements.md) | K | Interactive history, statements and exceptions | 13 | 8–12k |
| [15](15-batch-status-and-reconciliation-screens.md) | K | Batch status and reconciliation screens | 14 | 7–11k |
| [16](16-repeatable-demonstration-and-skills.md) | L | Repeatable banking demonstration and operational skills | 15 | 6–9k |
| [17](17-release-evidence-and-offline-ci.md) | L | Sanitized release evidence and offline CI | 16 (evidence convention begins in 01) | 6–9k |
| [18](18-independent-qa-isolation.md) | L | Independent QA isolation and narrow verification runner | 17 | 7–10k |
| [19](19-modern-online-equivalence-contract.md) | M | Online modernization equivalence contract | 18; explicit approval to begin full-stack modernization | 7–10k |
| [20](20-modern-csharp-online-inquiry.md) | M | Modern C# banking inquiry comparison | 19; explicit approval for local browser interface | 8–12k |
| [21](21-modern-csharp-transaction-equivalence.md) | M | Modern C# transaction workflow comparison | 20 | 10–14k |
| [22](22-evaluation-design-and-scoring.md) | N | Stronger AI evaluation tasks and quality scoring | 18; may follow 21 for online tasks; explicit approval for any paid runs | 6–10k |
| [23](23-bounded-ai-comparison-trials.md) | N | Bounded comparative AI trials | 22; explicit per-batch model spend and MVS test authorization | 5–8k planning/analysis + separately approved capped experiment runs |

\* **Planning estimates, not guaranteed quotas.** The current Claude subscription, remaining daily usage, model, input context, caching and QA overhead are unknown. Estimates refer to combined generated assistant/agent tokens for the planned session including QA, not total input/output or billed tokens. One day/session per plan is the target, not a calendar deadline. A deterministic test run may take minutes without consuming agent tokens while waiting. The paid experiments in 23 have separate model usage/spend, approved one small batch at a time; they are not included in the planning/analysis estimate. Use the actual allowance visible to the operator; never invent metrics. If remaining usage will not support the whole plan, subdivide it into even smaller separately accepted vertical slices *before* implementing. Reserve at least 30% of remaining capacity for tests, rollback, QA and handoff, and stop early if the reserve is threatened. Never defer tests to force a daily completion.

### Milestones

- **Phase J — Integrity, recovery and operational safety** (01, 02, 03, 04, 05, 06, 07, 08, 09).
- **Phase K — Interactive banking expansion** (10, 11, 12, 13, 14, 15).
- **Phase L — Demonstration and independent verification** (16, 17, 18).
- **Phase M — Online modernization comparison — later, approval-gated** (19, 20, 21).
- **Phase N — AI engineering evaluation — later, approval-gated** (22, 23).

Start with **01**, not the whole backlog in one prompt. Complete and accept each predecessor before proceeding. The order is deliberately conservative; the operator may approve a revised order only if dependencies and the working demonstration are preserved.

## Working method for each plan

1. **Start from an accepted baseline.** Read CLAUDE.md, current HANDOFF, prior plan acceptance records and the referenced files only. Confirm branch, current source commit, installed MVS load modules/config and live health. Reconcile stale documentation with actual state. Do not reset the pilot or destroy uncommitted local work. Check remaining daily usage and identify the limited files/behavior to change. Reuse existing scripts and skills.
2. **Protect the last accepted system.** Use isolated worktree or equivalent source staging and dedicated synthetic test datasets / restorable cold baseline. Serialize access to shared MVS resources. Do not allow two Hercules instances to share writable DASD; do not overwrite the working demo or leave incompatible load modules, copybooks or dataset layouts. If isolation is not yet possible, request an approved safe staging/recovery plan before mutating.
3. **Implement only the selected numbered plan.** Use one primary implementer with targeted specialist assistance if needed, plus independently restricted QA. Prefer deterministic scripts for execution, calculations and verification. Do not spawn a full team by default. Keep the change cohesive; avoid unrelated refactors.
4. **Approve disruptive or externally consequential actions.** Explicit operator approval remains required for shutdown/IPL, restore, reset of persistent data, configuration or system changes, additional licences/toolchains, any paid experiments and GitHub push. A numbered plan is not itself that approval. Keep network listeners loopback-only, passwords in macOS Keychain, third-party packages outside Git.
5. **Verify the specific acceptance tests and common suite.** Baseline failures must be diagnosed, not hidden. Use actual MVS compilation and execution where applicable. When business semantics change, update requirements and modernization contracts, all affected implementations and tests within the accepted slice. Review intentionally changed golden masters independently; no bulk regeneration or weakening assertions to achieve a pass.
6. **Promote only a coherent accepted deployment.** Restore the normal demonstration environment: correct program/map versions, matching layouts, valid control files, no unexplained requests or queued work, no abandoned session preventing batch, operator-approved fixture state. If incomplete, roll back to the last accepted source/deployment/data state or keep the incomplete work isolated. Never leave the active system half-migrated. If rollback cannot be proved, stop and notify the operator.
7. **Independent QA and evidence.** Record exact tested commit, actual results and job identifiers, source/environment identity, independent expected results, screenshots and known limitations. Keep evidence concise. For plans before 17, record a small sanitized manual manifest; 17 automates this. Do not record credentials, raw sensitive listings or DASD.
8. **Commit and hand off.** Update the relevant runbook, decisions, journal and handoff; include the plan number, status (accepted/blocked), source and deployment IDs, QA verdict and manual demonstration instructions. Commit locally after acceptance. Push only if explicitly approved for that implementation. Stop; do not implement subsequent plans until the operator chooses one.

## Common acceptance suite — every plan

All plans must leave the *previously accepted* functionality working, not just demonstrate a new isolated component. Run the existing deterministic checks on the agreed isolated synthetic baseline; use the authoritative current command syntax and adapt to the selected plan's approved changes:

- `uv run scripts/status.py`: actual Hercules/MVS health and socket audit; no unexplained security exposure.
- `uv run python -m unittest discover -s tests/unit`: all applicable offline unit checks.
- `uv run scripts/regress.py payroll`: MVS payroll regression (record output and return codes).
- `uv run scripts/banktest.py`: MVS banking regression with expected reports and golden comparisons. This suite modifies designated test data; never point it at persistent demonstration or user data without permission and a verified restoration procedure.
- `uv run scripts/banktest.py --impl NAME`: offline parity for all six registered implementations. Read the registry for current names. For an approved contract change, update affected modern versions and review revised fixtures as part of the same accepted slice.
- `uv run scripts/onlinetest.py`: complete applicable online scenarios, including two users and recovery. Confirm test dataset isolation; it resets pilot data. If a truly equivalent accepted test runner supersedes these commands, record why and what it verifies.
- Any additional plan-specific tests and independent QA review.
- Manual demo smoke test in **actual c3270** using the current runbook: connect to 127.0.0.1:3270, log in, launch `EXEC 'HERC02.OBANK.CLIST(OBANK)'` or its approved successor, perform account inquiry, submit a synthetic transfer, observe pending vs posted, complete the day safely with no KICKS session holding batch files, reopen and inspect the correct balances/status. Include the plan-specific demonstration. If a feature or experiment is optional, the full existing banking demo must still work.

Before destructive test suites, confirm approved fixture reset/restore and preserve the demonstration baseline. Full suites consume execution time but should be run via deterministic tooling with concise summaries rather than feeding large logs into the model. If the daily allowance cannot accommodate debugging and gate completion, stop or split before changing the active system; do not claim a partial pass.

## Acceptance record template

Use a concise record (e.g. `docs/reviews/evidence/PLAN-XX-acceptance.md` or existing QA documentation convention); don't create empty placeholders now.

- Plan ID and title / status / date.
- Starting source and deployment commit identities; ending tested source and deployment IDs.
- Actual scope and approved deviations.
- Explicit approvals obtained (including destructive/paid operations if applicable).
- Common suite and plan-specific results, job IDs/return codes, fixture checksums, environment versions, redacted screen/evidence locations.
- Token usage and cost as reported by the model/client, or unavailable; estimated values clearly labeled.
- QA verdict, findings and resolutions. Critical/high integrity findings block acceptance.
- Exact manual demonstration command/menu steps and expected outcomes; confirm actual c3270 smoke test and normal ready state.
- Backup/migration/rollback status and any remaining risks.
- Next recommended plan (not automatic approval).

## Prompt to execute one plan in Claude Code

```text
Read CLAUDE.md, docs/HANDOFF.md, docs/reviews/00-improvement-plan-index.md
and docs/reviews/PLAN-FILE.md. Follow only the selected plan and its
common acceptance contract. First verify the current source, MVS and demo
baseline, dependencies, and available daily usage. Budget implementation,
independent QA, recovery and handoff within this session. Keep the last
accepted deployment demonstrable. Ask before disruptive operations or
additional spend. Do not begin any other plan. At completion, run the
acceptance suite and actual 3270 demonstration, update evidence and handoff,
make a local commit, and stop. No push until I explicitly authorize it.
If blocked, preserve or restore the last accepted working system and report.
```

Replace PLAN-FILE.md with one filename from the table. For 01, use `01-recoverable-kicks-baseline.md`. This is a staged backlog, not a single mega-prompt.
