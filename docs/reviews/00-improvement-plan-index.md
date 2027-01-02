# 00 — Numbered improvement plans: execution guide and index

**Created:** 2026-12-30  
**Repository:** JanLangeDK/mainframe  
**Baseline review:** [2026-12-30 independent architecture and implementation review](2026-12-30-independent-architecture-review.md) (reviewed commit b8331037bf8f4e10473ee2a1bc016be8ea0d1359).  
**Plan status (2027-01-01):** All 26 original packages (01–23 plus 19A, 21A, 21B) are recorded accepted. Phase O: 24 to 29 are accepted; 30 was closed as inconclusive after one of at least three blocks; 31 is accepted (one part, one run), 32 is accepted ([report](../BLIND-MODERNIZATION.md)), and every paid run needs its own approval. See [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md) and current handoff.

**Phase P update (2027-01-02):** The control slices of plans 33 (both slices) to 40 are accepted: evidence/PLAN-33 to PLAN-40-acceptance.md, [common acceptance](evidence/PHASE-P-common-acceptance.md). **One block of plan 33 was measured (no difference in right answers, provisional), nothing else; none of the eight questions is answered** ([state of the research](../AI-NATIVE-PROCESS-RESEARCH.md)). No approval for paid runs or application changes. See the [Phase P research protocol](phase-p-ai-native-process-research.md).

## Purpose

Deliver the review's recommendations in small, independently accepted, demonstrable slices. Each numbered plan is intended to be achievable in one bounded Claude Code working session/day, subject to the actual allowance remaining. After every accepted plan, the native MVS/KICKS banking system must work and be demonstrable on the Mac; the last accepted baseline remains available if a plan fails.

The original scope covered the independent review's recommended phases J–N. Phase O adds only the follow-up research into blind rule discovery, defect detection, independent specification, controlled agent comparisons and scoped experimental modernization; it does not expand the accepted banking product. No Kubernetes, cloud hosting, Docker, microservices, new external databases, new languages, additional transaction monitors, new agent framework, or other speculative infrastructure. Do not reopen CICS/INTERCOMM feasibility. Existing customer/account creation after initial load was identified as missing but not proposed in the reviewed Phase K roadmap; it is not added here. The explicit end goal is a complete, independently runnable .NET version of the accepted banking application, with a modern browser interface and the same externally observable business behavior as the improved MVS/KICKS reference. Plans 01–18 must all be accepted before starting Plan 19 or any new .NET online application development. Maintaining the six existing batch implementations and their shared tests during legacy improvements is required compatibility work, not permission to start the modern online application. Phase M is local only and approval-gated; the mainframe remains runnable throughout.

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
| [19A](19A-dotnet-application-foundation.md) | M | .NET banking application foundation | 19 | 8–12k |
| [20](20-modern-csharp-online-inquiry.md) | M | Modern C# banking inquiry comparison | 19A; explicit approval for local browser interface | 8–12k |
| [21](21-modern-csharp-transaction-equivalence.md) | M | Modern C# transaction workflow comparison | 20 | 10–14k |
| [21A](21A-dotnet-reports-and-operations.md) | M | .NET history, statements, reports and operations | 21 | 8–12k |
| [21B](21B-dotnet-full-application-acceptance.md) | M | Complete .NET banking application acceptance | 21A | 7–10k |
| [22](22-evaluation-design-and-scoring.md) | N | Stronger AI evaluation tasks and quality scoring | 21B; explicit approval for any paid runs | 6–10k |
| [23](23-bounded-ai-comparison-trials.md) | N | Bounded comparative AI trials | 22; explicit per-batch model spend and MVS test authorization | 5–8k planning/analysis + separately approved capped experiment runs |
| [24](24-isolated-undocumented-legacy-environment.md) | O | Isolated undocumented legacy environment | 23 accepted; owner approves storage/isolation and staging access | 8–12k |
| [25](25-blind-business-rule-discovery.md) | O | Blind business rule discovery | 24 accepted; fresh reference freeze and explicit approval for any model experiment | 7–10k + approved run cap |
| [26](26-business-rule-discovery-scoring.md) | O | Business rule discovery accuracy | 25 accepted; reference remains sealed from discovery | 8–12k |
| [27](27-controlled-defect-injection.md) | O | Controlled defect injection and mutation testing | 26 accepted; owner approves isolated staging use if needed | 8–12k |
| [28](28-independent-specification-and-test-generation.md) | O | Independent specification and test generation | 27 accepted; owner available to resolve ambiguous rules | 8–12k |
| [29](29-improved-ai-evaluation-framework.md) | O | Improved AI evaluation design and harness | 28 accepted; no paid runs required | 10–14k |
| [30](30-repeated-ai-comparison-trials.md) | O | Repeated bounded AI comparison trials | 29 accepted; explicit per-batch model, run count, time and spend approval | 5–8k planning/analysis + separately capped runs |
| [31](31-blind-modernization-experiment.md) | O | Blind modernization experiment | 30 accepted or owner accepts documented inconclusive pilot; 28 contract approved; explicit model run and staging authorization | 8–12k per vertical slice + separately capped runs |
| [32](32-comparative-results-and-architecture-documentation.md) | O | Comparative results and architecture documentation | 31 accepted for declared slice; prior trial limitations documented | 6–9k |
| [33](33-ai-native-process-redesign.md) | P | AI-native process redesign | 32 accepted; common Phase P gate; fresh task pack and owner-approved scope | 7–10k control slice + separately approved runs if applicable |
| [34](34-human-decision-optimisation.md) | P | Human decision optimisation | 33 protocol/control accepted; new sealed decision scenarios; owner available | 6–9k control slice + separately approved runs if applicable |
| [35](35-institutional-knowledge-discovery.md) | P | Institutional knowledge discovery | 34 accepted controls; lawful fresh synthetic source pack; curator separated | 7–10k control slice + separately approved runs if applicable |
| [36](36-evidence-based-agent-autonomy.md) | P | Evidence-based agent autonomy | 34 and 35 accepted controls; separately approved synthetic policy and sandbox | 7–10k control slice + separately approved runs if applicable |
| [37](37-persistent-ai-workforce.md) | P | Persistent AI workforce (bounded simulation) | 36 boundary controls accepted; 33 event schema; isolated simulation only | 8–11k control slice + separately approved runs if applicable |
| [38](38-reusable-organisational-skills.md) | P | Reusable organisational skills | 35 knowledge register, 37 workflow/state controls accepted | 6–9k control slice + separately approved runs if applicable |
| [39](39-end-to-end-transformation-economics.md) | P | End-to-end transformation economics | 33–38 accepted control protocols and available measured run/event records | 6–9k control slice + separately approved runs if applicable |
| [40](40-continuous-improvement-and-research-synthesis.md) | P | Continuous improvement and research synthesis | 33–39 controls accepted; measured block required for model claims, otherwise report preparedness only | 7–10k control slice + separately approved runs if applicable |

\* **Planning estimates, not guaranteed quotas.** The current Claude subscription, remaining daily usage, model, input context, caching and QA overhead are unknown. Estimates refer to combined generated assistant/agent tokens for the planned session including QA, not total input/output or billed tokens. One day/session per plan is the target, not a calendar deadline. A deterministic test run may take minutes without consuming agent tokens while waiting. The paid experiments in 23 and Phases O and P have separate model usage/spend, approved one small batch at a time; they are not included in the planning/analysis estimate. Use the actual allowance visible to the operator; never invent metrics. If remaining usage will not support the whole plan, subdivide it into even smaller separately accepted vertical slices *before* implementing. Reserve at least 30% of remaining capacity for tests, rollback, QA and handoff, and stop early if the reserve is threatened. Never defer tests to force a daily completion.

### Milestones

- **Phase J — Integrity, recovery and operational safety** (01, 02, 03, 04, 05, 06, 07, 08, 09).
- **Phase K — Interactive banking expansion** (10, 11, 12, 13, 14, 15).
- **Phase L — Demonstration and independent verification** (16, 17, 18).
- **Phase M — Complete .NET banking application — after all mainframe improvements, approval-gated** (19, 19A, 20, 21, 21A, 21B).
- **Phase N — AI engineering evaluation** (22, 23; accepted).
- **Phase O — Blind legacy discovery, controlled experiments and scoped independent modernization** (24 to 29 accepted; 30 closed as inconclusive; 31 and 32 accepted).

- **Phase P — AI-native process transformation research** (33–40: control slices accepted; 33: one block measured, provisional).

The original roadmap began at 01. Phase O is now concluded as recorded above; start Phase P with **33**, not the whole backlog in one prompt. Complete and accept each predecessor before proceeding. The order is deliberately conservative; the operator may approve a revised order only if dependencies and the working demonstration are preserved. In particular, the gate after 18 is mandatory before 19/19A or any new .NET online application work.

## Phase O execution gate — applies to 24–32

Preserve both accepted independent banking applications and the six batch implementations. The experiment is not a new product release. Follow the [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md) and plan-specific acceptance criteria. The public repository is a possible contamination source: use allowlisted source exports, fresh isolated contexts, evaluator-only private storage and fresh private synthetic variations/holdouts; do not claim that public code was unseen by the model. Block network/repository access and prove confinement of agent-written executable code and child processes before running it; if not possible, restrict to non-executing tasks and report the blocker. Keep unretired answers, mutation recipes, raw logs and identifying keys outside public Git. Separate owner/reference curator, discovery, specification and independent tests, implementation and assurance roles. All paid experiments require fresh explicit approval of models, number of runs, per-run/batch caps and time bounds. No new stack, application feature, deployment or unrestricted model run is authorized. Each accepted slice must include both real 3270 and standalone .NET browser demonstrations and independent QA, and leave the accepted demonstrations unchanged. For Plan 30, additional balanced batches are separate daily checkpoints; for Plan 31, additional capabilities are separate accepted vertical slices. A whole-bank blind rewrite is not a one-session task. Do not call a failed or incomplete experiment a successful modernization.

## Phase P execution gate — applies to 33–40

The [research protocol](phase-p-ai-native-process-research.md) is mandatory alongside the common acceptance suite and existing Phase O safety constraints. Keep both banks and all six equivalents working, use only synthetic data and separate control acceptance from empirical success. Each plan's first control slice fits a bounded session; real-model comparisons require separate capped approval, and repeated blocks are separate daily checkpoints. No private workplace content or new infrastructure. Start only the owner's selected plan.

## Strategic end goal: complete .NET banking application (original roadmap, delivered)

The legacy application is the reference implementation, not a disposable prototype. The modern version was planned as a native local **C# / .NET 10 banking application using ASP.NET Core** (proposed architecture; verify the installed SDK and approve any added dependency). Use a simple modular monolith: browser UI → application use cases → reusable domain/business rules → file-backed persistence and existing approved batch services/report generation. Keep the current C# semantic CLI and contract working. Extract reusable code as needed rather than copying business rules into web handlers. Local file persistence is the initial design; any database, external hosting, microservice or production deployment is outside this roadmap and would require a separate decision.

The complete modern application shall support the final accepted legacy functions: synthetic user/role access, customer search/detail, account selection and inquiry, posted and pending balances, deposits, withdrawals, transfers, request retry/lookup, rejection outcomes, history, available statements and exceptions, authorized day processing/status, interest and fees through batch logic, reconciliation, recovery, persistence and a repeatable demonstration. Scope follows the accepted legacy baseline: features not delivered on the mainframe (such as post-load customer/account creation if still absent) are not silently invented in the modern app. A visually distinct web UI is appropriate; matching business behavior, not a screen-for-screen visual clone, is the goal. The app must run independently on the Mac and use independent synthetic data; do not make a browser wrapper around s3270 or permit the modern application to access live DASD. Compare both systems using the same semantic inputs and independently reviewed expected outcomes, never shared writable files.

**Hard gate:** all legacy Plans 01–18 must be implemented, accepted and demonstrable, with the final source/deployment versions and test results recorded, before new .NET application implementation starts. Plan 19 freezes its external workflow contract against that baseline. Plan 19A starts the app foundation, then 20, 21, 21A and 21B build and verify it in working increments. Do not start Phase N until 21B is accepted; no evaluation experiments are a substitute for application engineering.

### Mandatory .NET-readiness gate for every plan 01–18

This is an acceptance requirement, not an instruction to develop the web app early. In each plan's handoff or acceptance record, record:

- Which business rules, stable use cases, data meanings, observable statuses, error/rejection codes, financial rounding, security/role decisions, restart/idempotency guarantees or report outputs changed (or explicitly state no change).
- Updated source references, requirements, copybook/data contracts, and independently calculated expected outcomes for any changed behavior. Preserve exact decimal, date, encoding/collation, signed numeric and record-format semantics at the external boundary. Separate legacy implementation details from business semantics.
- Synthetic inputs and machine-readable, sanitized test fixtures or exportable reports necessary to replay the same use case in .NET. A screenshot alone is insufficient. Use semantic identifiers or documented mappings where generated IDs differ; freeze expected results in the legacy reference, not the future .NET code.
- Whether the existing C# semantic CLI and all other registered batch equivalents remain compatible with the approved batch contract. If a batch contract changes, adapt/verify affected equivalents in the same accepted slice; do not accumulate unaddressed compatibility debt. Preserve the previously accepted baseline/goldens and independently approve new versions.
- Document intentional differences (e.g. stronger atomic persistence in the modern implementation versus interrupted MVS updates), and never translate an identified integrity defect as a required feature. Verify equivalent safe final results and externally visible outcomes rather than copying unsafe internal mechanisms.
- Evidence identity: source/deployment commit, test run and QA verdict, reproducible demonstration instructions. QA records pass, not applicable or a specific blocker for this readiness gate.

### Mainframe plan outputs needed for the eventual .NET application

| Plan | Deliverable to carry forward into modernization |
|---|---|
| 01 | Reproducible, restorable legacy reference baseline and demo fixtures |
| 02 | Explicit safe reset, environment status and secret-safe operating contract |
| 03 | Mutating operation identity and uncertain-outcome/retry semantics |
| 04 | Posting state machine, exact-once observable behavior and restart tests |
| 05 | Business-day lifecycle, authorized phase sequencing, refusal/commit criteria |
| 06 | Per-account and per-transaction reconciliation rules and independent negative fixtures |
| 07 | Extraction mapping, pending/extracted lifecycle, partial-failure recovery expectations |
| 08 | Posted/rejected lifecycle and freshness/coherence guarantees for online views |
| 09 | Recovery/failure test scenarios and clear limitations |
| 10 | Role/permission matrix and request ownership/recovery rules |
| 11 | Bounded query/paging contract, request-retention and freshness policy |
| 12 | Customer/account inquiry fields, validation errors and stable use cases |
| 13 | Deposit, withdrawal and transfer capture/validation/posting fixtures |
| 14 | History, statement and exception report content/filters/status contract |
| 15 | Operations, business-day status and reconciliation workflow |
| 16 | Shared human-readable end-to-end presenter scenario and expected outcomes |
| 17 | Versioned sanitized evidence manifests and reproducible fixture integrity |
| 18 | Independent QA snapshot, verification runner and accepted final baseline |

The final target is not modernization in isolation; a presenter can perform the same accepted banking scenario against both products on the Mac and verify matching financial results and business outcomes.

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
- .NET-readiness gate outcome and the contract/fixture/evidence changes or explicitly no change.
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

Replace PLAN-FILE.md with one filename from the table. All 40 plans have been worked through; what is left are paid trials of Phase P, each with its own approval (AI-NATIVE-PROCESS-RESEARCH.md, Open). Phase O is historical; for any repeat, read the follow-up findings, preserve the independent browser demo, and apply the Phase O gate above. This is a staged backlog, not a single mega-prompt.
