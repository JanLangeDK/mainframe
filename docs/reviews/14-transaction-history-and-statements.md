# 14 — Interactive history, statements and exceptions

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-14-acceptance.md) |
| Prerequisites | 13 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §14 Phase K. |

## Objective

Provide meaningful read-only banking reports in the 3270 application.

## Bounded implementation scope

1. Add bounded, paged BMS transaction history for an authorized account, showing request IDs, posting date, status, rejection reason and amounts without exposing unrelated customers.
2. Display existing batch-generated statement and exception results through a verified native read-only dataset/report mechanism. Clearly indicate last completed date and whether a month-end statement exists; do not generate fake financial reports.
3. Reuse existing batch report logic or frozen report artifacts; preserve exact rounding and distinguish pending requests from posted history.
4. Test paging, empty history, rejection, monthly statement availability, access restrictions and navigation.

## Plan-specific acceptance criteria

- [x] A teller can view posted and rejected transactions and the available statement for an authorized account, with results matching actual batch output.
- [x] No direct financial changes arise from report viewing; bounded inquiry and all existing menu/actions still operate.

## Demonstration checkpoint

Show a posted transfer and a rejected request in history, then open a statement and compare it with known batch output.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Batch statements](../../banking/cobol/BKSTM.cbl)
- [Exceptions](../../banking/cobol/BKEXC.cbl)
- [Online pilot](../online/POC.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
