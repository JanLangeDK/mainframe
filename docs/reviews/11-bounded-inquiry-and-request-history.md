# 11 — Bounded inquiry and request history scalability

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-11-acceptance.md) |
| Prerequisites | 10 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §7, QA M3. |

## Objective

Remove unbounded full-file browsing from ordinary account inquiry before adding history screens.

## Bounded implementation scope

1. Measure a reproducible baseline using the existing volume generator on test data. Verify native VSAM search/index/alternate-key capabilities; select the simplest proven approach (bounded separate index/materialized view or archive of completed requests) without external storage.
2. Preserve the single durable capture record and avoid introducing unsafe multi-record updates. Any derived index must be rebuildable and have documented freshness, recovery and consistency checks.
3. Define bounded paging/limits, distinguish historical versus current pending data, and retain traceability of issued/completed requests and authorized idempotent retry windows.
4. Run at least existing 3k/12k/30k scales plus a safe larger dataset if within verified capacity; record actual latency and evidence, not extrapolated success.

## Plan-specific acceptance criteria

- [x] Ordinary inquiry no longer scales with all retained requests, or has an explicitly tested hard bound and safe archive policy. At chosen demonstrated scale it stays comfortably below KICKS task limit.
- [x] Pending totals, authorization, duplicate prevention, archived lookup/recovery and restart behave correctly. Full demo still works.

## Demonstration checkpoint

Compare inquiry on small and larger synthetic datasets, browse bounded results and post a transfer normally.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [OBINQ](../../banking/online/cobol/OBINQ.cbl)
- [Pilot performance](../online/POC.md)
- [Volume generator](../../tests/online/OBVOLG.cbl)
- [Independent review](2026-12-30-independent-architecture-review.md)
