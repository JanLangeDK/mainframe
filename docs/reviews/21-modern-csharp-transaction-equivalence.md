# 21 — Modern C# transaction workflow comparison

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-21-acceptance.md) |
| Prerequisites | 20 |
| Session budget target | 10–14k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14 Phase M. |

## Objective

Build the core financial transaction workflow of the independent .NET banking application, reusing existing C# business rules and the frozen equivalence contract. Full reporting and final acceptance follow in 21A and 21B.

## Bounded implementation scope

1. Add browser-based synthetic deposit/withdrawal/transfer request capture, confirmation, lookup/retry and status using shared C# application/domain services. Enforce idempotency, authorization, exact decimal arithmetic and pending/posted distinction on the server. Use independent file-backed persistence and existing approved C# batch logic; specify any intentional atomicity differences. No calls to MVS.
2. Run isolated modern and KICKS workflows against the same approved fixtures, not a shared live dataset. Compare rejection reasons, request identity mapping, final balances, history and reconciliation; test restart/ambiguous retry where contract requires.
3. Provide a bounded modern day-processing action and reconciliation view that does not alter the MVS instance; document architectural differences and limits.
4. Add deterministic end-to-end equivalence tests and presenter instructions. No broader language/UI conversions or infrastructure.

## Plan-specific acceptance criteria

- [x] Accepted core financial workflows succeed in both implementations with matching independently expected outcomes; negative, duplicate and restart cases meet the documented contract. Reports/operations completeness is not claimed before 21A/21B.
- [x] Mainframe and C# launch independently and are demonstrable; all existing batch regression contracts remain intact.

## Demonstration checkpoint

Run the same transfer/deposit/withdrawal scenario through 3270 and the modern C# interface and show matching end-of-day results.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [C# semantic source](../../modernization/banking/csharp/semantic/)
- [Modernization comparison](../../modernization/banking/README.md)
- [Evaluation framework](../../evaluation/README.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
