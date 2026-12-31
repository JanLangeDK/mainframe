# 22 — Stronger AI evaluation tasks and quality scoring

| Field | Value |
|---|---|
| Phase | N |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-22-acceptance.md) |
| Prerequisites | 21B; complete .NET app and all mainframe improvements accepted; explicit approval for any paid runs |
| Session budget target | 6–10k generated tokens, subject to actual available usage |
| Review traceability | Review §12, Phase N. |

## Objective

Make the next evaluation round discriminate on correctness and engineering quality instead of merely repeating a saturated pass-rate result.

## Bounded implementation scope

1. Select one or two representative harder tasks from the accepted banking implementation (e.g. idempotent posting or an online recovery requirement). Freeze the base, task spec, hidden checks and independent quality rubric.
2. Extend existing harness only as needed to measure actual Skill tool calls, separate Director/delegation/QA variants, capture extra validated QA findings, and compare agent API time/elapsed time/cost estimates accurately.
3. Validate noop/oracle and adversarial checks under the documented non-adversarial threat model. Preserve clean check-tree isolation; grade correctness, regression, evidence and risk handling without inventing token/cost data.
4. Prepare a bounded trial matrix and per-run budget; do not run paid model experiments as part of this design plan unless separately approved.

## Plan-specific acceptance criteria

- [x] Negative control fails and oracle passes; rubric and variant definitions are versioned, reproducible and ready for approved trials.
- [x] Skill usage is measured, not inferred; both the mainframe and independent .NET demos remain unaffected.

## Demonstration checkpoint

Show the working banking app, then demonstrate the evaluator's deterministic oracle/negative-control results on the frozen task.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Evaluation methodology](../../evaluation/README.md)
- [Previous results](../../evaluation/RESULTS.md)
- [Variants](../../evaluation/variants.json)
- [Independent review](2026-12-30-independent-architecture-review.md)
