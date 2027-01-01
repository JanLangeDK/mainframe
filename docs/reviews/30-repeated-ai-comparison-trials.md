# 30 — Repeated bounded AI comparison trials

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Closed as **inconclusive** by the owner on 2027-01-01 after block 1 of at least 3 ([evidence](evidence/PLAN-30-acceptance.md)). Further blocks are possible, each with a new approval |
| Prerequisites | 29 accepted; explicit per-batch model, run count, time and spend approval |
| Session budget target | 5–8k planning/analysis + separately capped runs generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-4 |

## Objective

Collect matched repeated measurements without overclaiming general superiority.

## Bounded implementation scope

1. Pre-register task versions, variants, same starting snapshot, environment, main model, budget, rubric, success/invalid/timeout rules and primary outcomes. Start with one or two discriminating tasks; run in randomized or counterbalanced serial blocks. Explicitly approve model and hard maximum per run/batch plus daily allowance before each batch; no automatic retries or substitution.

2. Target at least three repeats per task/variant cell across separately approved days as a descriptive pilot, not statistical power. Begin with A vs C, then B/D/E only when relevant skills/QA models are genuinely available and approved; preserve balanced comparisons. If sample insufficient, mark incomplete or inconclusive and state what remains.

3. Measure functional correctness, rule discovery, defect detection, false positives, test coverage where defined, quality rubric, recovery, confirmed extra findings, human interventions, actual delegation/skill usage, time, token usage and estimated cost. Include all initiated runs and missing values; separate invalid harness runs, failures and timeouts.

4. After each batch restore staging, verify normal demonstrations, publish sanitized observations only and do not expose hidden holdouts. Define cost per successful completed run with denominator; distinguish estimates from charges. Report descriptive dispersion and paired differences, not statistical superiority from tiny or confounded samples.

## Plan-specific acceptance criteria

Ticked for block 1 only; the series of at least three blocks is incomplete.

- [x] At least one explicitly approved balanced batch is completed or honestly marked inconclusive; all initiated runs accounted for and cost/time caps enforced. Further repeats require new approval and acceptance checkpoints.
- [x] Unblind only after recorded scoring; fidelity and confounds reported, no unsupported aggregate claims, no silent removal of failed runs.
- [x] Both apps verified after each batch, evidence/teardown reviewed independently; if no model runs approved, plan remains proposed/blocked.

## Demonstration checkpoint

Show comparison table for actually run configurations and limitations, then both original demos.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-30-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
