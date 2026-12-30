# 06 — Account- and transaction-level reconciliation

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-06-acceptance.md) |
| Prerequisites | 05 |
| Session budget target | 10–14k generated tokens, subject to actual available usage |
| Review traceability | F01/F02, review §6. |

## Objective

Detect compensating account errors that aggregate reconciliation cannot detect.

## Bounded implementation scope

1. Derive expected movements from independent inputs and the approved rules: account, transaction identity, amount, debit/credit legs, fees, interest and rejection outcomes. Reconcile opening and closing balances per account and verify per-transaction legs, counts and control totals; reject missing, duplicate or unmatched legs.
2. Use the current COBOL/VSAM/JCL conventions and a bounded sort/merge or comparable verified technique. Retain the existing aggregate checks and output/report compatibility where feasible.
3. Build a targeted negative fixture with 100.00 intended transfer and a compensating double posting; ensure the failure is detected even if the global balance remains unchanged. Add missing-leg and misallocated-account cases.
4. Update the modern implementations against the approved observable contract, independent expected results and golden-master procedure; do not regenerate fixtures automatically.

## Plan-specific acceptance criteria

- [x] Compensating errors are rejected and prevent commit; correct transfer, interest, fee, month-end and restart results pass.
- [x] Legacy and modern implementations agree on accepted behavior and applicable report/return-code contracts. New negative cases fail for the intended reason and no unrelated business rules change.

## Demonstration checkpoint

Show the correct 100.00 transfer reconciles and a controlled compensating-error test is rejected, then return to normal demo state.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [BKREC](../../banking/cobol/BKREC.cbl)
- [BKRRULE](../../banking/cobol/BKRRULE.cbl)
- [Requirements](../banking/REQUIREMENTS.md)
- [Golden tooling](../../scripts/mflib/golden.py)
- [Independent review](2026-12-30-independent-architecture-review.md)
