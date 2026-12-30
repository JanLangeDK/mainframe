# 05 — Business-day phase and commit gates

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-05-acceptance.md) |
| Prerequisites | 04 |
| Session budget target | 10–14k generated tokens, subject to actual available usage |
| Review traceability | F02, related handoff findings. |

## Objective

Enforce required processing phases and successful reconciliation on MVS rather than relying solely on the Python scheduler.

## Bounded implementation scope

1. Extend the accepted phase model from 04 with minimum required success markers for validation, backup, posting, interest, reconciliation and applicable statements/exceptions. Bind them to the business date and current run, reject stale controls.
2. Guard each mutating job and BKCOMIT before destructive or financial operations. Serialize check and update correctly; fail closed on missing/corrupt controls. Specify restart and commit interruption handling, including potential SYSCTL/history inconsistency.
3. Keep normal day and verified restart operational. Explicitly decide treatment of skipped business dates and intentional exceptions in the requirements; do not introduce new financial policy without approval.
4. Update changed observable behavior in relevant modern equivalents and independently review modified negative golden fixtures. Scope only phase and commit controls, not new reconciliation algorithms.

## Plan-specific acceptance criteria

- [x] Direct commit without successful required phases, wrong date, failed reconciliation, stale controls and repeated commit are refused without closing the day or duplicating history.
- [x] Valid month end and ordinary day complete; interrupted commit is recoverable or fails closed with a tested operator procedure.
- [x] Normal posting and restart demonstration, legacy/modern regression results, and date-specific history are correct.

## Demonstration checkpoint

Show an attempted premature close rejected; run the proper chain and show a successful day close and posted balance.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [BKCOMIT](../../banking/cobol/BKCOMIT.cbl)
- [BKCTL](../../banking/cobol/BKCTL.cbl)
- [BKCOMIT JCL](../../banking/jcl/BKCOMIT.jcl)
- [Chain](../../scripts/mflib/chain.py)
- [Independent review](2026-12-30-independent-architecture-review.md)
