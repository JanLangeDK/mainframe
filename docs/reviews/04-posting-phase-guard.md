# 04 — On-MVS posting guard and safe restart

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: evidence/PLAN-04-acceptance.md |
| Prerequisites | 03 |
| Session budget target | 10–14k generated tokens, subject to actual available usage |
| Review traceability | F01, QA R3-2. |

## Objective

Make duplicate or out-of-sequence BKPOST execution fail safely even when submitted directly to JES2.

## Bounded implementation scope

1. Recompute existing failure examples independently and reproduce duplicate posting only in isolated test data. Approve an explicit business-day transition model before changing record layouts; choose the smallest compatible persistent guard.
2. Enforce day/open-state and prior posting status in MVS code/JCL before work outputs are deleted or account balances are rewritten; protect against concurrent or repeated direct jobs using appropriate MVS allocation/serialization. Mark posting in progress before mutating; ambiguous interruption requires verified restore, not blind retry.
3. Ensure BKREST restores the correct day and authorizes exactly the intended restart. Do not treat a marker alone as atomic with account updates; test failure at the boundary and recover via the existing backup strategy.
4. Update affected requirements, copybooks, JCL, batch/online integration and the six modern implementations only as required by the changed public contract. Preserve unaffected golden results; independently review any intentionally changed negative fixtures.

## Plan-specific acceptance criteria

- [x] Direct BKPOST before day open, wrong date, and repeated invocation after a successful post are refused without modifying balances, history or prior work outputs.
- [x] Injected failure after a partial posting requires verified restore and restarts to the same independently calculated balances exactly once; normal and online batch flows still work.
- [x] Accepted legacy plus modern test suites reflect the same approved contract; no stale load modules or mixed schema.

## Demonstration checkpoint

Submit a 100.00 transfer, post once, deliberately attempt a duplicate job on the isolated dataset, show refusal and unchanged balances in 3270.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [BKPOST JCL](../../banking/jcl/BKPOST.jcl)
- [BKPOST COBOL](../../banking/cobol/BKPOST.cbl)
- [BKCTL](../../banking/cobol/BKCTL.cbl)
- [QA](../qa/online-pilot-review.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
