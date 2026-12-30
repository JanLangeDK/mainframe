# 10 — Online roles, authorization and request ownership

| Field | Value |
|---|---|
| Phase | K |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-10-acceptance.md) |
| Prerequisites | 09 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | F04, review §§6,13. |

## Objective

Make the synthetic multi-user banking demo demonstrate real authorization rather than relying on TSO login alone.

## Bounded implementation scope

1. Define a minimal teller/supervisor or inquiry-only role matrix and explicit account access rules approved by the operator. Use verified TSO/KICKS identity, not user-entered identity or screen labels. Reuse HERC01/HERC02; no passwords in application files.
2. Enforce authorization on inquiry, request creation and lookup/recovery, including reserved but not-yet-written request IDs. Persist ownership or use a verified equivalent strategy; handle simultaneous same-ID requests deterministically and do not expose other users' data.
3. Document role assignments, administrative setup and audit fields in synthetic data; avoid separate authentication or external identity infrastructure.
4. Adjust previous concurrency tests to test authorized same-ID retries and unauthorized cross-user attempts with clear error messages.

## Plan-specific acceptance criteria

- [x] Both users can perform permitted actions; unauthorized inquiry, transfer and request recovery are refused server-side with no data modification.
- [x] Legitimate retry and ambiguous outcome recovery work for the authorized user; concurrency and full demo continue.

## Demonstration checkpoint

Log in as each user and show allowed and denied operations, then submit and post a permitted transfer.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [OBXFR](../../banking/online/cobol/OBXFR.cbl)
- [OBINQ](../../banking/online/cobol/OBINQ.cbl)
- [PENDREC](../../banking/online/copybooks/PENDREC.cpy)
- [Independent review](2026-12-30-independent-architecture-review.md)
