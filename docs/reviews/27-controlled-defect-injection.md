# 27 — Controlled defect injection and mutation testing

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2026-12-31 ([evidence](evidence/PLAN-27-acceptance.md)); the task for a model is prepared, not run |
| Prerequisites | 26 accepted; owner approves isolated staging use if needed |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-3, F24-5 |

## Objective

Test whether agents detect real defects and whether the deterministic tests catch them.

## Bounded implementation scope

1. Start with two small local synthetic mutants (rounding and duplicate posting or reconciliation), plus an unchanged control. Define mutation operator, expected observable change and independently computed counterexample before execution. Extend later to overdraft, calendar, authorization, EBCDIC and recovery only in separate accepted slices.

2. Apply each change to a disposable copy, never accepted bank source, golden masters, load libraries or demo data. For MVS mutations use only isolated staging with independent DASD and rollback checks after specific approval. Mutant recipes, oracle and assignment remain private.

3. Verify original passes, each non-equivalent mutant fails at least one independently authored targeted check, and unchanged control is not flagged as mutated. Classify equivalent mutants, survivors, compile errors and harness errors separately; report denominators.

4. Prepare agent detection task with clean/mutated exports and identical instructions; record defect location, behavior, confidence and evidence, not just generic warnings. Model runs only under separately approved cap; deterministic controls are mandatory.

## Plan-specific acceptance criteria

- [x] At least two known non-equivalent mutants demonstrably killed, clean control passes and all changed files discarded after use; no weakening of existing tests.
- [x] Mutation score and false-positive denominator distinguish clean controls, equivalent mutants, unexecuted/invalid cases and confirmed defects.
- [x] QA verifies oracle, isolation and teardown. No published hidden recipes or unapproved execution/spend.

## Demonstration checkpoint

Show clean-pass vs mutant-fail proof and, if approved, discovery score without revealing holdouts.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-27-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
