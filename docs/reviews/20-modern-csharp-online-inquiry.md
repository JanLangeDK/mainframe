# 20 — Modern C# banking inquiry comparison

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-20-acceptance.md) |
| Prerequisites | 19A; explicit approval for local browser interface |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | Review §9, recommended C# browser comparison; no new infrastructure. |

## Objective

Deliver the first usable banking browser workflow in the independent ASP.NET Core/.NET application, on the accepted foundation from 19A.

## Bounded implementation scope

1. Build on the accepted .NET host and shared application/domain services from 19A. Use the approved ASP.NET Core rendering approach and a visually distinct, loopback-only modern browser UI. Preserve the existing C# CLI and no external database, cloud, Docker, microservices or new framework dependency without approval.
2. Implement local login/role enforcement, customer search/detail and account selection/inquiry, including posted and pending values and basic bounded read-only history. Enforce authorization in application use cases, not UI labels. Use separate synthetic data and workflow fixtures; no mainframe communication or direct live DASD access. Full reports/history and mutations are subsequent plans.
3. Use a visually distinct modern interface, exact arithmetic and authorization consistent with the accepted contract. Make it clear that this is a separate modern equivalent, not a 3270 replica.
4. Compare output to KICKS inquiry fixtures and preserve all six existing batch implementations.

## Plan-specific acceptance criteria

- [x] Same approved inquiry inputs yield equivalent observable results on the tested workflows; unauthorized access is refused.
- [x] Both mainframe and modern read-only application can be started and demonstrated locally; modern inquiry works even without a mainframe connection. No new infrastructure or external hosting.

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
