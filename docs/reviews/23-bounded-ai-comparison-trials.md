# 23 — Bounded comparative AI trials

| Field | Value |
|---|---|
| Phase | N |
| Status | Prepared, waits for the owner's approval of the cost: [evaluation/TRIALS.md](../../evaluation/TRIALS.md) |
| Prerequisites | 22; explicit per-batch model spend and MVS test authorization |
| Session budget target | 5–8k planning/analysis + separately approved capped experiment runs generated tokens, subject to actual available usage |
| Review traceability | Review §12, Phase N. |

## Objective

Run a small controlled batch of trials and produce an evidence-based comparison while protecting normal demonstration availability.

## Bounded implementation scope

1. Choose the approved task, model and two or more separately defined orchestration variants. Execute only one bounded trial batch within actual remaining allowance; repeat on later days as needed. Do not assume previous USD estimates equal current charges or subscription token allowance.
2. Use same base, inputs, checks, environment and comparable conditions; serialize MVS experiments and restore accepted load modules and demo data after every run. Do not let test branches replace the working demonstration deployment.
3. Report scored correctness, extra confirmed findings, actual skill usage, refusal counts, API time, elapsed and reported token/cost estimates; record unavailable values as unavailable and distinguish harness errors from agent failures.
4. Capture results and limitations. Do not claim significance from a small sample. Additional trials need new approval and the same end-of-day acceptance process.

## Plan-specific acceptance criteria

- [ ] Approved trial batch completes or is explicitly inconclusive, with clean teardown and evidence; no unapproved spend or leaked data.
- [ ] Existing source/load modules and both independently runnable demonstrations restored and verified, QA confirms valid evidence and no regression. Each trial batch independently leaves both systems demonstrable.

## Demonstration checkpoint

Run baseline banking demo after experiment teardown and present the comparison of the actually completed trial batch.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Evaluation results](../../evaluation/RESULTS.md)
- [Harness](../../scripts/evaluate.py)
- [Evaluation README](../../evaluation/README.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
