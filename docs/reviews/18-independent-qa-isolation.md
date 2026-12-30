# 18 — Independent QA isolation and narrow verification runner

| Field | Value |
|---|---|
| Phase | L |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-18-acceptance.md) |
| Prerequisites | 17 |
| Session budget target | 7–10k generated tokens, subject to actual available usage |
| Review traceability | Review §11; QA regex-filter limitation. |

## Objective

Improve governance without pretending a command allowlist is an OS sandbox.

## Bounded implementation scope

1. Separate immutable reviewed source snapshots, verification work directories and evidence output using existing local tools and macOS capabilities. Implement a narrow, deterministic QA runner with explicit allowed checks and writable test-output locations.
2. Do not run arbitrary agent-generated programs with broad permissions on the normal checkout; enforce or verify source read-only behavior as supported. Keep live MVS test mutations explicitly scoped to isolated test fixtures, serialized, and authorized.
3. Test attempts to modify source through permitted verification tooling, altered tests, output path escapes, and legitimate offline/online QA cases. Fail closed if policy cannot be enforced; document remaining OS-level limitations honestly.
4. Update QA agent tool references and release evidence to identify snapshot/runner versions. Re-run a representative previously accepted demo.

## Plan-specific acceptance criteria

- [x] Legitimate QA works on a clean source snapshot and its evidence is separate. Source mutation attempts are refused or detected and invalidate acceptance; synthetic live checks do not alter the accepted deployment.
- [x] No unsupported claim of complete sandbox isolation; direct 3270 demo and existing suite still pass.

## Demonstration checkpoint

Show the QA report, immutable source/commit identity and successful banking demonstration.

## .NET modernization readiness

Complete the mandatory .NET-readiness gate for this plan in [Plan 00](00-improvement-plan-index.md#mandatory-net-readiness-gate-for-every-plan-0118), including the plan-specific carry-forward deliverable. Document changed or unchanged rules, contracts, independently verified fixtures and compatible C# batch behavior; keep the mainframe as the reference. Do not start new .NET online application development until all Plans 01–18 are accepted. QA must explicitly record this gate.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [QA agent](../../.claude/agents/qa.md)
- [QA guard](../../.claude/hooks/qa_bash_guard.py)
- [Evaluation isolation](../../scripts/mflib/evaltree.py)
- [Independent review](2026-12-30-independent-architecture-review.md)
