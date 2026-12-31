# 24 — Isolated undocumented legacy environment

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-24-acceptance.md) |
| Prerequisites | 23 accepted; owner approves storage/isolation and staging access |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-1, F24-2, F24-3 |

## Objective

Build a source-only experiment boundary, not a second application.

## Bounded implementation scope

1. Inventory and freeze the accepted source commit, release manifests and demonstration state. Define a manifest allowlisting COBOL/JCL/copybooks/BMS and essential interface metadata only; remove existing README/requirements, modern versions, tests, Git history/remotes, prior agent transcripts, caches, hidden answers and links to the public repository. Do not use a normal worktree with accessible history.

2. Create an isolated export and fresh agent session using the existing evaluation harness where practical. Define source-only and optional controlled-runtime modes. Default to source-only; mediated read-only synthetic observation through a dedicated staging copy is separately approved and bounded; no direct normal-MVS or host credentials.

3. Define evaluator-only local/private storage outside the public repository, identity/hash manifest and access matrix. Record provenance and threat model (including public code/model exposure); design a fresh private synthetic variation of a small business rule for a later holdout, kept unpublished. No paid runs.

4. Probe forbidden reads, parent paths, Git history, cached transcripts, browser/network/Git tools, normal MVS endpoints, credentials and evaluator storage using harmless canary sentinels. Check child processes and generated code, not just tool names; if executable isolation cannot be proved, disable execution in discovery and mark runtime mode blocked.

## Plan-specific acceptance criteria

- [x] Manifest and deterministic probe show only allowlisted files; every attempted forbidden access is blocked or the run is invalid, and no secret/reference is revealed in logs.
- [x] Fresh export reproduces hashes and cannot recover removed material; public-training contamination and remaining isolation limits are stated honestly.
- [x] Source-only smoke discovery using a scripted control is repeatable; runtime access remains disabled unless separately approved and proven isolated.

## Demonstration checkpoint

Show the clean export inventory and canary refusals; run the two unchanged banking demos.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-24-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
