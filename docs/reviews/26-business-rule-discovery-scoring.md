# 26 — Business rule discovery accuracy

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2026-12-31 ([evidence](evidence/PLAN-26-acceptance.md)) |
| Prerequisites | 25 accepted; reference remains sealed from discovery |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-3, F24-5 |

## Objective

Measure discovery rather than judge a persuasive narrative.

## Bounded implementation scope

1. Curator atomizes the selected reference scope into stable rule obligations (condition, outcome and exception where meaningful), with separate observed vs intended/defective/ambiguous labels. Freeze matching rubric before inspecting discovery output; record any unavoidable later changes as a new version, not retroactive tuning.

2. Implement a deterministic schema/citation validator and scoring adapter with reviewed semantic mapping: correct, partial, missing, unsupported/contradicted, duplicate and unresolved; citation checks do not prove semantic correctness. Define denominator and precision/recall/F1 on unambiguous atoms, report partials and ambiguities separately and do not reward duplicates.

3. Use independently authored positive, missing, hallucinated, contradictory, duplicate and ambiguous scripted controls. Compare discoverer output with sealed oracle only in evaluator context; adjudicate edge cases with owner, record disagreements and evidence.

4. Produce a sanitized report with counts, representative public examples, confidence/calibration limits and separate public vs private results. Do not publish hidden rule variants or mapping keys.

## Plan-specific acceptance criteria

- [x] Noop/empty output scores zero recall; oracle scores full on unambiguous atoms; deliberately false and duplicate rules do not increase score; ambiguity is not scored as a hallucination merely for being flagged.
- [x] Independent QA can reproduce counts from immutable inputs and maps; semantic decisions have justification, citation validity and uncertainty separately visible.
- [x] Report actual scores or unavailable, not invented precision; no rule extraction truth claim beyond the frozen scope.

## Demonstration checkpoint

Show scorecard for scripted controls and the recorded pilot, including missing and unsupported rules.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-26-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
