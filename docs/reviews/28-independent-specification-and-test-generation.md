# 28 — Independent specification and test generation

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2027-01-01 ([evidence](evidence/PLAN-28-acceptance.md)); nothing built from the contract yet |
| Prerequisites | 27 accepted; owner available to resolve ambiguous rules |
| Session budget target | 8–12k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-3, F24-5 |

## Objective

Separate discovery, specification, test design, implementation and assurance for the chosen slice.

## Bounded implementation scope

1. Define role-specific input/output manifests and fresh contexts: A discovery output, B specification from authorized discovery evidence, independent expected-outcome design, C implementation from owner-approved contract only, D assurance using sealed holdouts. B may ask for controlled source evidence but cannot see original truth set; separate expected-outcome author from implementation. Do not pass hidden cases or grader keys to C.

2. Convert discovery findings into explicit behavior, stable identifiers and scenarios (success, exception, duplicate/retry, exact decimal/collation or recovery where applicable). Record observed legacy behavior vs intended requirements, and unresolved questions. Human owner resolves disagreements; never assume a legacy defect should be copied.

3. Derive expected results independently (hand calculation or simple checked reference model), with rationale and data lineage; freeze public-facing contract and keep independent holdout cases private. If discovery missed a rule, record the correction as human-assisted and distinguish it from blind discovery.

4. Dry-run role handoff with scripted fixtures, canaries and one small accepted specification; paid independent agent sessions separately authorized and budgeted.

## Plan-specific acceptance criteria

- [x] Each role's input manifest is verified; sealed oracle cannot be read in implementation context; QA tests blocked access including executable paths.
- [x] Contract traceability maps every agreed obligation in the slice to at least one deterministic expected result; unresolved material questions block implementation.
- [x] Control demonstrates that shared wrong interpretation can be caught by an independent oracle; approval of intentional divergences and human interventions recorded.

## Demonstration checkpoint

Walk through a recovered rule, its independent test and owner decision without disclosing private holdouts.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-28-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
