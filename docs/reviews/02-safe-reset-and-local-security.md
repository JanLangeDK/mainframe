# 02 — Safe reset and local security checks

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: evidence/PLAN-02-acceptance.md |
| Prerequisites | 01 |
| Session budget target | 6–9k generated tokens, subject to actual available usage |
| Review traceability | F06, review §13 (listener audit and redaction). |

## Objective

Remove avoidable operational hazards without changing the banking business rules.

## Bounded implementation scope

1. Require explicit confirmation for operator-initiated destructive resets, make dataset scope and consequences visible, and adapt automated tests to use a deliberately provisioned isolated test reset path. Review existing bank.py reset and obank.py reset; protect both without breaking test setup.
2. Make status.py fail closed on lsof failure, malformed output or unknown listener state. Keep loopback checks; verify actual ports on Mac.
3. Redact secrets at the evidence boundary before persistence or display, including job-card credentials and common error paths. Use synthetic credential fixtures; preserve report semantics.
4. Document confirmation and secret-safe operation; do not alter system configuration or Keychain entries.

## Plan-specific acceptance criteria

- [x] Missing confirmation does not change any dataset; approved reset affects only the designated test/demo data.
- [x] Listener audit distinguishes verified loopback from inspection failure; redaction tests show fixture secrets absent from evidence, and normal job collection still works.
- [x] Full normal transfer demo succeeds.

## Demonstration checkpoint

Show a refused unconfirmed reset, safe status output, and a normal account inquiry/transfer with no exposed credentials.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [obank.py](../../scripts/obank.py)
- [status.py](../../scripts/status.py)
- [jobs.py](../../scripts/mflib/jobs.py)
- [Runbook](../RUNBOOK.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
