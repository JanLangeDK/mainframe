# 07 — Recoverable online extraction

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-07-acceptance.md) |
| Prerequisites | 06 |
| Session budget target | 8–11k generated tokens, subject to actual available usage |
| Review traceability | F03, review §5/§8. |

## Objective

Guarantee a safe recoverable boundary when requests are extracted into batch input.

## Bounded implementation scope

1. Specify the pending/extracted lifecycle, date binding, immutable request identity and handling of partial extract output. Keep capture as one record; never post directly online.
2. Make OBEXTR rerunnable after an interruption without losing or duplicating requests; ensure BKBKUP cannot open the day on incomplete or mismatched extract data. Preserve wrong-date safeguards and prohibit online/batch conflicting access.
3. Test interrupted extraction before and after a state change, stale or partial output, invalid date, and retry after disconnection. Use deterministic failpoints or controlled JCL failure in isolated test datasets; distinguish simulated failure from genuine MVS execution.
4. Preserve all previous status and pending balance semantics.

## Plan-specific acceptance criteria

- [x] All captured requests remain traceable; re-extraction of the same accepted input produces the required set exactly once, with no omission or duplicate posting.
- [x] Existing KICKS concurrency, debugger failure and batch restart tests remain successful; no unapproved dataset changes.

## Demonstration checkpoint

Submit two requests, interrupt extraction in the isolated scenario, resume and show that each posts once.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [OBEXTR](../../banking/online/cobol/OBEXTR.cbl)
- [OBDAYCK](../../banking/online/cobol/OBDAYCK.cbl)
- [Online QA](../qa/online-pilot-review.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
