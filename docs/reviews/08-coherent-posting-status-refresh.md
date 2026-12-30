# 08 — Coherent online status and balance refresh

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-08-acceptance.md) |
| Prerequisites | 07 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | F03, review §§6,8. |

## Objective

Prevent the teller interface from presenting a posted request against stale account balances as though the data were coherent.

## Bounded implementation scope

1. Add a durable completion/refresh state keyed to the accepted business day. Use an online access/refresh gate or equivalent small proven design; distinguish pending, extracted, posted/rejected and unavailable/stale states.
2. Make OBSTAT and OBDONE/refresh individually safe to retry after partial completion. Ensure request outcome is traceable, verify the expected refresh generation and forbid opening an apparently current online view before coherence is restored.
3. Test failures inside OBSTAT, between status and refresh, during refresh and before releasing the online gate. Ensure retry cannot repost or reopen a completed day.
4. Keep application navigation working; clearly communicate why the online view is temporarily closed or stale and how the operator resolves it.

## Plan-specific acceptance criteria

- [x] No inconsistent view is represented as current after any injected refresh failure. Recovery runs without reposting completed transactions.
- [x] Normal teller workflow resumes on both users after refresh and shows current balances and correct status.

## Demonstration checkpoint

Show a controlled refresh-in-progress/unavailable status, recover it, and display the correct posted balances and request status.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [OBSTAT](../../banking/online/cobol/OBSTAT.cbl)
- [OBDONE](../../banking/online/jcl/OBDONE.jcl)
- [OBANK CLIST](../../banking/online/clist/OBANK.clist)
- [Demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
