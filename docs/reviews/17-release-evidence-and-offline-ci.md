# 17 — Sanitized release evidence and offline CI

| Field | Value |
|---|---|
| Phase | L |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-17-acceptance.md) |
| Prerequisites | 16 (evidence convention begins in 01) |
| Session budget target | 6–9k generated tokens, subject to actual available usage |
| Review traceability | Review §§8,13. |

## Objective

Make the laboratory independently reviewable from GitHub without requiring access to the Mac or leaking raw evidence.

## Bounded implementation scope

1. Define a small release-evidence manifest schema with tested source commit, environment versions, case outcomes, JES2 identifiers/return codes, evidence checksums, QA verdict and open findings. Generate it deterministically and redact secrets before committing.
2. Add lightweight offline CI for Python unit tests, static checks and golden/report manifest integrity; pin the toolchain appropriately. No live MVS, Keychain access, secret injection or paid infrastructure. If GitHub Actions usage/charges need authorization, leave a local runner and request approval before enabling paid use.
3. Verify manifests on fixtures and deliberate corruption. Mark execution as local, CI or recorded evidence accurately; never imply an offline check executed MVS.
4. Update documentation for reproducibility and reviewer workflow; avoid committing raw job listings/DASD.

## Plan-specific acceptance criteria

- [x] A reviewer can identify the exact tested source and verify sanitized artifact checksums; fixtures detect a corrupted golden file and secret patterns.
- [x] Offline checks run cleanly either in authorized CI or the documented local runner; live demonstration remains available and evidence identifies the actual run scope.

## Demonstration checkpoint

Show the 3270 app, then open the corresponding release manifest and offline verification summary.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Golden code](../../scripts/mflib/golden.py)
- [Git ignore](../../.gitignore)
- [QA](../qa/online-pilot-review.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
