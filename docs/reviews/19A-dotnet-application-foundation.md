# 19A — .NET banking application foundation

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-19A-acceptance.md) |
| Prerequisites | 19; all 01–18 accepted; explicit Phase M approval |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14; explicit .NET end goal in Plan 00 |

## Objective

Establish a maintainable independent .NET banking application while preserving the existing C# semantic CLI and the frozen MVS reference contract.

## Bounded implementation scope

1. Verify the installed .NET SDK and current C# code; use the existing .NET 10 toolchain. Propose a simple modular monolith with ASP.NET Core (built-in shared framework), application use cases, reusable domain rules, persistence, reporting and existing batch services. Choose minimal built-in rendering approach, not a new frontend framework.
2. Extract or expose reusable C# domain and batch application functionality without duplicating rules in UI handlers. Preserve the current CLI invocation, result contract and all six modern regression suites. Where a new boundary is needed, test it through application-level calls.
3. Define typed request/response and domain models from Plan 19, with decimal arithmetic, consistent date semantics, user identity, request IDs, role policies and business-day state. Keep repository/storage adapters isolated from the domain. Use independent local synthetic file persistence; do not call MVS, JES2, s3270 or access mainframe DASD during normal application execution.
4. Create a minimal loopback-only ASP.NET Core host skeleton, health/start/stop instructions and tests for dependency boundaries, persistence initialization and executable CLI compatibility. No banking screens or extra packages in this plan. No external database, hosting or infrastructure.

## Plan-specific acceptance criteria

- [x] C# CLI and all registered batch implementations pass their existing tests; reusable application/domain interfaces are verified against frozen fixtures without duplicated financial logic.
- [x] The .NET host starts, responds to local health checks and stops cleanly with synthetic data even when MVS connectivity is unavailable. Actual c3270 baseline demo remains operational. No new service infrastructure.

## Demonstration checkpoint

Show the mainframe banking demo, the existing C# CLI result, and the independent .NET host starting successfully. Do not represent the host skeleton as a finished banking UI.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the budget estimate is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate the existing 3270 workflow and the new .NET capability side by side whenever applicable, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [C# semantic source](../../modernization/banking/csharp/semantic/)
- [Modern contract](../../modernization/banking/CONTRACT.md)
- [Plan 19](19-modern-online-equivalence-contract.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
