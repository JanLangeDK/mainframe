# 13 — Interactive deposits and withdrawals

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-13-acceptance.md) |
| Prerequisites | 12 |
| Session budget target | 9–13k generated tokens, subject to actual available usage |
| Review traceability | Review §14 Phase K. |

## Objective

Extend the visible banking workflow with existing batch transaction types, not new financial business rules.

## Bounded implementation scope

1. Add BMS entry and confirmation for deposit and withdrawal. Represent each as one durable pending request with type, identity, amount and audit fields; use exact monetary arithmetic, authorized access and the existing retry/status semantics.
2. Adapt extraction to the existing validated batch transaction record formats. Keep financial posting, funds checks, fees and rejection rules in the existing COBOL batch logic. Preserve old transfer records or implement an explicitly verified migration if necessary.
3. Extend pending summaries and history/status views to distinguish request types. Reject invalid and unauthorized input; show recorded vs actually posted outcomes.
4. Add independently derived tests for valid deposit, valid withdrawal, insufficient funds, duplicate retry, interrupted submit and posting restart. Avoid adding new payment types.

## Plan-specific acceptance criteria

- [x] Deposit and withdrawal appear pending before batch, post once when valid and remain traceable when rejected; balances and reconciliation match independent expected amounts.
- [x] All existing transfer, concurrency, restart and modernization regressions still pass; no mixed record format after deployment.

## Demonstration checkpoint

Deposit 100.00, withdraw 25.00, show both pending, post the day and verify the net +75.00 balance change (use a synthetic account without additional fee/interest conditions).

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Online COBOL](../../banking/online/cobol/)
- [TRANREC](../../banking/copybooks/TRANREC.cpy)
- [Banking requirements](../banking/REQUIREMENTS.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
