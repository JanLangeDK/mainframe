# 15 — Batch status and reconciliation screens

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-15-acceptance.md) |
| Prerequisites | 14 |
| Session budget target | 7–11k generated tokens, subject to actual available usage |
| Review traceability | Review §14 Phase K. |

## Objective

Make end-of-day progress and reconciliation visible to a demonstrator without bypassing operation guards.

## Bounded implementation scope

1. Expose the authoritative accepted business-day state, phase results, last completed date and reconciliation summary in a BMS operations view. Read actual control/job/report evidence, not fabricated status.
2. Use an authorized supervisor role for sensitive operation controls; retain existing safe host command for day execution if KICKS file allocation or historical capabilities prevent safe online submission. Do not submit a batch that waits on its own terminal session.
3. Document the transition from online menu to host operator action and back. If a truly safe native launch path is available and can fit this plan, use it only after confirming separation and no self-deadlock; otherwise defer direct launch and state why.
4. Test completed, pending, refused and failed/restart states plus safe re-entry after batch.

## Plan-specific acceptance criteria

- [x] 3270 status and reconciliation display matches authoritative batch evidence; unauthorized actions fail closed.
- [x] Demo can complete a business day without manual JCL editing, and no operator path bypasses 04–08 safeguards.

## Demonstration checkpoint

Show a pending request, close online as documented, execute the day safely, reopen and show the posted balance and reconciliation summary.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Chain](../../scripts/mflib/chain.py)
- [SYSCTL](../../banking/copybooks/SYSCTL.cpy)
- [Demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
