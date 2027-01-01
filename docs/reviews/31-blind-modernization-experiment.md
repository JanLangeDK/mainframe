# 31 — Blind modernization experiment

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Prepared, no model run yet ([rules](../../evaluation/blind/build/README.md)); waits for the owner's approval of one paid build |
| Prerequisites | 30 accepted or owner accepts documented inconclusive pilot; 28 contract approved; explicit model run and staging authorization |
| Session budget target | 8–12k per vertical slice + separately capped runs generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-1, F24-2, F24-3, F24-6 |

## Objective

Port an unfamiliar source-only capability into a standalone .NET experimental implementation.

## Bounded implementation scope

1. Start with one bounded end-to-end slice, e.g. account inquiry plus an exact-decimal posting/rejection path, using the role-separated output from 28. Compare public-reference and fresh private synthetic holdout results separately. Do not attempt a full bank rewrite in one session.

2. Fresh implementation context gets only approved contract, explicit semantic inputs/outputs and public examples needed to work; no existing .NET/batch implementation, prior output, hidden expected results or reference answers. Use native C#/.NET 10 and a small CLI or browser workflow as appropriate, separate data and process; no MVS calls. Keep prototype outside accepted deployment and public repo until holdouts retire and owner approves publication.

3. Run generated code only under proven confinement (no host secrets, evaluator oracle, live MVS or public network); otherwise block. Run deterministic concealed acceptance using independently frozen inputs/results, compare against original MVS and accepted .NET within documented semantics, record failures and intentional differences; test restart/duplicate controls where in scope.

4. Record interventions and time/cost, rule corrections, coverage and unresolved gaps. Do not silently add knowledge from existing implementation after evaluation. Expand toward full contract only through separately approved vertical slices with own acceptance; no claim of full application parity until all 11 workflows/194 steps or approved successor contract pass plus recovery and independence checks.

## Plan-specific acceptance criteria

- [ ] One complete scoped capability runs independently with isolated synthetic state, passes its declared holdout or is reported as failed/blocked; successful acceptance requires passing scope-specific functional and regression checks.
- [ ] Independent QA verifies no access to reference solutions, frozen oracle, result identity, intentional differences and actual run conditions; public-source/model exposure caveat remains.
- [ ] Original two products and six batch implementations unchanged and demonstrable. No promotion of experimental code to production/demo baseline.

## Demonstration checkpoint

Show original and experimental outputs on an approved non-hidden scenario, with scope clearly labeled.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-31-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
