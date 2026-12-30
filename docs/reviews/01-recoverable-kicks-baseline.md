# 01 — Recoverable KICKS baseline

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: evidence/PLAN-01-acceptance.md |
| Prerequisites | Existing accepted KICKS pilot; no later plan. |
| Session budget target | 6–9k generated tokens, subject to actual available usage |
| Review traceability | F05, review §§5, 8, 13. |

## Objective

Adopt KICKS for the laboratory subject to operator approval; prove that the working Mac installation can be restored without risking the original system.

## Bounded implementation scope

1. Confirm live health, current git revision, free space, KICKS package provenance, licence scope, users and baseline tests. Record actual status instead of trusting stale handoff entries.
2. Ask approval for graceful shutdown, cold backup, restart and isolated restore rehearsal. Use existing backup/restore scripts and preserve the original installation, credentials, DASD and port settings.
3. Create a post-KICKS cold archive and checksums; verify the archive, record package hashes and sanitized local configuration templates. Restore to a separate directory, with distinct loopback ports, or use an approved non-concurrent isolated rehearsal; never share writable DASD.
4. Boot the restored instance, run representative account inquiry and pending-transfer/posting flow there with synthetic data, then stop it gracefully and return the normal instance to its prior running, secured state. Document exact restore and rollback instructions.

## Plan-specific acceptance criteria

- [x] Post-KICKS archive verified, restoration actually rehearsed, representative test and c3270 demonstration succeed on the restored instance.
- [x] Normal instance restarts, retains approved data and network bindings, and passes the baseline demonstration; no changes to original dataset contents beyond approved test activities.

## Demonstration checkpoint

Show the restored copy's account inquiry and a controlled transfer from pending to posted, then demonstrate the normal instance again.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Handoff](../HANDOFF.md)
- [Backup script](../../scripts/backup.py)
- [KICKS installation](../online/INSTALL.md)
- [Demo runbook](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
