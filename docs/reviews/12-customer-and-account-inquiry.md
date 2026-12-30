# 12 — Customer search and account navigation

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-12-acceptance.md) |
| Prerequisites | 11 |
| Session budget target | 7–10k generated tokens, subject to actual available usage |
| Review traceability | Review §14 Phase K; existing missing interactive customer functionality. |

## Objective

Deliver a visible customer-centric navigation workflow on genuine 3270 screens.

## Bounded implementation scope

1. Add a BMS customer search/detail view and account selection/list using verified KICKS COBOL facilities and read-only posted customer/account data. Use bounded queries and existing authorization.
2. Reuse the BMS navigation conventions, PF keys, state and existing account inquiry; display customer/account status and informative not-found/invalid input responses.
3. If a dedicated online customer copy is required, use the refresh/coherence mechanism from 08 and fail closed while incomplete. No financial or customer-master creation in this plan.
4. Extend s3270 tests and update demo instructions/screenshots.

## Plan-specific acceptance criteria

- [x] User can find a synthetic customer, view permitted accounts and enter account inquiry; invalid or unauthorized selection is safely rejected.
- [x] Account balance and transfer behavior remain unchanged; new maps and programs compile and actually execute on MVS.

## Demonstration checkpoint

From the main menu, search for a customer, choose an account and show the posted/pending balance, then return to the menu.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Banking requirements](../banking/REQUIREMENTS.md)
- [Online source](../../banking/online/)
- [Demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
