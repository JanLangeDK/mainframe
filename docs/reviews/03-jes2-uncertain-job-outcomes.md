# 03 — JES2 uncertain job outcomes and bounded terminal actions

| Field | Value |
|---|---|
| Phase | J |
| Status | Accepted 2026-12-30: evidence/PLAN-03-acceptance.md |
| Prerequisites | 02 |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | F07, review §13. |

## Objective

Prevent a timed-out client from allowing unsafe repeat JCL submissions.

## Bounded implementation scope

1. Add a minimal persistent in-flight submission record: operation ID, job name, JES2 number when known, submission/completion state and evidence offsets. Store outside Git under existing protected runtime directories; do not store credentials or full decks.
2. Serialize mutating submissions until an uncertain earlier submission is resolved; support read-only status/reconciliation and a documented authorized resolution path. An unknown job number is not proof of no submission.
3. Use bounded terminal subprocess reads and teardown; preserve useful sanitized diagnostics when s3270 stalls. Do not automatically cancel an unknown JES2 job or retry a mutating job.
4. Add deterministic unit tests using fake spool/terminal sources, then reproduce a controlled queued-job timeout with synthetic data on MVS.

## Plan-specific acceptance criteria

- [x] Timeout before or after JES2 job identification cannot trigger a duplicate mutating submission. A queued job later completing is correlated and resolved correctly.
- [x] A stuck terminal action returns within a documented bound; normal c3270/s3270 and job submission still work.
- [x] Recovery leaves queue clean or explicitly resolved; accepted demo works.

## Demonstration checkpoint

Show queued/uncertain job status, resolve it once, then post a new synthetic transfer normally.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [jobs.py](../../scripts/mflib/jobs.py)
- [spool.py](../../scripts/mflib/spool.py)
- [lock.py](../../scripts/mflib/lock.py)
- [terminal.py](../../scripts/mflib/terminal.py)
- [Independent review](2026-12-30-independent-architecture-review.md)
