# 16 — Repeatable banking demonstration and operational skills

| Field | Value |
|---|---|
| Phase | L |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-16-acceptance.md) |
| Prerequisites | 15 |
| Session budget target | 6–9k generated tokens, subject to actual available usage |
| Review traceability | Review §§11,14 Phase L. |

## Objective

Deliver a polished, reproducible demonstration without adding new application architecture.

## Bounded implementation scope

1. Define a short synthetic walkthrough covering login, customer search, account inquiry, deposit, withdrawal, transfer, rejected request, batch processing, reconciliation and history/statement; include a role-based access example.
2. Create an explicitly approved controlled reset or restoration of dedicated demo fixtures. Keep persistent user data separate; use the safeguards established in 01–03.
3. Add /bank-status, /bank-demo, /bank-test and /bank-day as thin skills around existing reliable automation, with direct operator confirmation for disruptive actions. Keep a fully manual c3270 path.
4. Capture sanitized real screens, a concise presenter script, recovery steps and repeatability evidence. Run the entire demo twice from known safe starting state; do not promise unimplemented customer/account creation.

## Plan-specific acceptance criteria

- [x] A human can complete the demo without editing COBOL or JCL; two controlled runs yield the same independently expected outcomes.
- [x] Every skill resolves to tested commands, reports actual evidence and respects confirmation requirements; no credential disclosure or accidental data reset.

## Demonstration checkpoint

Execute the complete presenter walkthrough from the Mac, including persistence after logout and login.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Demo runbook](../online/DEMO.md)
- [Skills](../../.claude/skills/)
- [Handoff](../HANDOFF.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
