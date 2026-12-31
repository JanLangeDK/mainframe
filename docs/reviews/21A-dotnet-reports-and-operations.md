# 21A — .NET history, statements, reports and operations

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-21A-acceptance.md) |
| Prerequisites | 21 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14; explicit .NET end goal in Plan 00 |

## Objective

Complete the remaining accepted user-facing banking and operations functions, reusing the existing C# domain and batch logic.

## Bounded implementation scope

1. Complete bounded account transaction history, pending and completed request lookup, filtering and paged views; display amounts, dates and status with the accepted semantic contract. Enforce server-side ownership and role permissions on every route/use case.
2. Add available monthly statements, interest and fee information, rejection/exception reporting and reconciliation views. Use actual C# batch-generated outputs and existing calculations; distinguish posted history from pending requests. Do not manufacture reports or duplicate financial calculations in the UI.
3. Complete the authorized day-processing operations view, showing actual phase progress, refusals, replay/restart and last completed date. Use the existing accepted .NET application/batch services, not MVS calls. Preserve fail-closed behavior and safe retry, and ensure the UI presents the true state after interruptions.
4. Test report content, month-end availability, unauthorized access, bounded paging, restart and reconciliation against approved fixtures and KICKS reference evidence. Preserve the CLI and existing .NET transaction flows.

## Plan-specific acceptance criteria

- [x] All accepted mainframe user-facing reports and operator controls in the Plan 19 capability matrix are present and demonstrable in .NET or any explicitly approved difference is evidenced; no omitted required function is silently marked complete.
- [x] Report values, accounting outcomes, authorization and recovery behavior match the accepted contract; the .NET application and MVS remain independently operable.

## Demonstration checkpoint

Demonstrate the same customer's history, rejected request, monthly statement, fee/interest result and reconciliation view in c3270 and the modern browser. Show an unauthorized operation refused.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the budget estimate is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate the existing 3270 workflow and the new .NET capability side by side whenever applicable, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Plan 14](14-transaction-history-and-statements.md)
- [Plan 15](15-batch-status-and-reconciliation-screens.md)
- [Plan 21](21-modern-csharp-transaction-equivalence.md)
- [Modern contract](../../modernization/banking/CONTRACT.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
