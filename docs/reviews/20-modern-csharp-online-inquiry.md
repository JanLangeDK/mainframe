# 20 — Modern C# banking inquiry comparison

| Field | Value |
|---|---|
| Phase | M |
| Status | Proposed — not started |
| Prerequisites | 19; explicit approval for local browser interface |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §9, recommended C# browser comparison; no new infrastructure. |

## Objective

Deliver a small read-only side-by-side comparison using the existing .NET toolchain and local files.

## Bounded implementation scope

1. Use the existing C# semantic implementation and a minimal local, loopback-only browser interface if approved. Reuse current .NET tooling; no external database, cloud, Docker, microservices or new framework dependency without approval.
2. Implement only customer/account inquiry and read-only posted/pending/history views against separate synthetic data and workflow fixtures; do not connect modern components directly to live MVS DASD or bypass the legacy security model.
3. Use a visually distinct modern interface, exact arithmetic and authorization consistent with the accepted contract. Make it clear that this is a separate modern equivalent, not a 3270 replica.
4. Compare output to KICKS inquiry fixtures and preserve all six existing batch implementations.

## Plan-specific acceptance criteria

- [ ] Same approved inquiry inputs yield equivalent observable results on the tested workflows; unauthorized access is refused.
- [ ] Both mainframe and modern read-only application can be started and demonstrated locally. No new infrastructure or external hosting.

## Demonstration checkpoint

Show an account in c3270 and then the equivalent C# inquiry on the Mac; compare posted/pending values.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [C# semantic source](../../modernization/banking/csharp/semantic/)
- [Modern contract](../../modernization/banking/CONTRACT.md)
- [Online demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
