# 32 — Comparative results and architecture documentation

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2027-01-01 ([evidence](evidence/PLAN-32-acceptance.md)) |
| Prerequisites | 31 accepted for declared slice; prior trial limitations documented |
| Session budget target | 6–9k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-1 through F24-6 |

## Objective

Make the new evidence understandable and reproducible without disclosing concealed material.

## Bounded implementation scope

1. Summarize discovery coverage, unsupported/missed rules, mutations, independent specification corrections, modernization equivalence scope and measured engineering outcomes. Separate observed results, human adjudication, estimates, failed/unfinished runs and open work.

2. Update experiment architecture diagrams, documentation, presenter walkthrough and sanitized aggregate evidence with commit/fixture hashes, versions and reproducibility instructions for public controls. Keep hidden inputs, answers, raw transcripts, private variations, assignment keys, credentials and test artifacts outside public Git; do not expose attack paths or personal data.

3. Compare original modernization with the blind experiment: explicitly state known requirements vs source-only scope, public exposure caveat, limits of small samples and intentional behavioral differences. Do not claim general performance or full migration beyond accepted scope.

4. Prepare an evidence-based outline for a follow-up article, not publication itself. List remaining gaps and recommendations; ask owner before expanding or releasing further private fixtures.

## Plan-specific acceptance criteria

- [x] Every quantitative claim traceable to a recorded run and denominator; unavailable/invalid noted. Independent QA checks figures, claims, redaction and links; no fabricated outcomes.
- [x] Reproducible public control demonstration and documented private-holdout procedure without disclosure; existing system remains demonstrable.
- [x] Owner receives one coherent evidence report, diagrams and handoff, with any next iteration separately approved.

## Demonstration checkpoint

Present the experiment architecture, scoped results and both original running applications.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-32-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
