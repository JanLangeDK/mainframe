# 09 — Operational crash, capacity and recovery acceptance

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-09-acceptance.md) |
| Prerequisites | 08 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | F03/F05, review §8. |

## Objective

Close the remaining high-value online operational test gaps on a recoverable synthetic environment.

## Bounded implementation scope

1. Using the isolated recovery environment from 01, test forced TSO cancellation while a KICKS file is open, a controlled simulated or actual MVS crash only with explicit approval, pending-file capacity exhaustion and damaged control records. Record which failures were actually induced and which are modeled.
2. Test reload/refresh, pending-record preservation, retry safety and operator procedures. Verify IDCAMS VERIFY behavior rather than assuming it repairs every situation.
3. Cover boundary test gaps relevant to recovery/financial behavior: guarded date inputs, zero amounts and month-end; add deterministic expected outcomes. Keep unrelated historical low-risk coverage gaps recorded instead of expanding this session.
4. Update recovery runbook and capture a fresh approved recoverable baseline if implementation or dataset formats changed.

## Plan-specific acceptance criteria

- [x] Every tested adverse event ends in normal recovery or explicit fail-closed state; restore normal demo before completion. No lost/duplicate request or unexplained balance discrepancy.
- [x] If an actual disruptive test is not approved, mark it unverified and do not claim the risk is closed. No advancement if a critical/high integrity risk remains.
- [x] Healthy post-recovery c3270 demo and independent QA.

## Demonstration checkpoint

Show a previously interrupted request's known outcome after reconnect/recovery and a fresh successful transfer.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Pilot limits](../online/POC.md)
- [QA](../qa/online-pilot-review.md)
- [Runbook](../RUNBOOK.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
