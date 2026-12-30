# 19 — Online modernization equivalence contract

| Field | Value |
|---|---|
| Phase | M |
| Status | Proposed — not started |
| Prerequisites | 18; explicit approval to begin full-stack modernization |
| Session budget target | 7–10k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14 Phase M. |

## Objective

Prepare the recommended modern C# online comparison without changing the mainframe or introducing infrastructure.

## Bounded implementation scope

1. Derive a small external workflow contract from the accepted KICKS application: identity/authorization, inquiry, request capture/retry, pending vs posted, posting/day transition, history and reconciliation. Map fields and behavior to the existing C# semantic batch implementation.
2. Create versioned synthetic workflow fixtures and independent expected outcomes, including partial-failure semantics and unavoidable intentional differences. Use the existing test runner and actual s3270 evidence; do not modernize every screen or language simultaneously.
3. Verify contract expectations against the mainframe; document which behaviors must be preserved and which would require new approval to change.
4. No new UI, database, cloud, container or service dependency in this plan.

## Plan-specific acceptance criteria

- [ ] Workflow contract and fixtures cover the accepted demo and can be verified against actual KICKS behavior; no unapproved business semantics change.
- [ ] Existing mainframe demo and batch modern equivalents still pass; the new contract has a QA-reviewed baseline.

## Demonstration checkpoint

Run the existing 3270 walkthrough and show the corresponding expected outcome table/fixture verification.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Modern contract](../../modernization/banking/CONTRACT.md)
- [Modernization README](../../modernization/banking/README.md)
- [Online demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
