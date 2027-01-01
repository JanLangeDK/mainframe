# 29 — Improved AI evaluation design and harness

| Field | Value |
|---|---|
| Phase | O — blind legacy modernization and empirical AI evaluation |
| Status | Accepted 2027-01-01 ([evidence](evidence/PLAN-29-acceptance.md)) |
| Prerequisites | 28 accepted; no paid runs required |
| Session budget target | 10–14k generated tokens, subject to actual available usage |
| Review traceability | [Follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md): F24-4 |

## Objective

Repair known measurement problems before another comparison.

## Bounded implementation scope

1. Read Plan 23 results and fix the bounded harness defects: explicit allowed layer test, T12 ambiguity and new discriminating case, actual per-command and run limits communicated to agents, timeout cancellation/teardown, and unanswered vs refused vs executed/unknown tool calls. Do not recast historical results.

2. Define matched variants: A single baseline; B single with relevant skills (no other tool/model changes); C director + specialists, QA explicitly disabled; D same director + independent QA; E D with different QA model only if explicitly available/approved. Keep all other inputs/budgets/checks stable or report unavoidable differences. Instrument actual Agent/Skill/model usage; verify variant separation by scripted probes. No substitute models.

3. Improve grading: redact helper/model/variant identifiers from exported reports, use random IDs and sealed key, grade before unblinding, log accidental unblinding and separate deterministic checks from subjective rubric. Use independently checked adversarial/noop/oracle controls and discriminating tasks beyond saturated hidden cases.

4. Reuse current harness rather than new framework; if scope exceeds budget split into separately accepted harness safety, variant separation and scoring vertical slices. Keep historical trial IDs and scores unchanged.

## Plan-specific acceptance criteria

- [x] Deterministic tests cover timing, denied/unknown calls, teardown, role/skill restrictions and grading redaction; invalid and unfinished runs cannot pass because leftover code passes.
- [x] All revised task versions discriminate noop/oracle and at least one known flawed solution; retain existing task validation or record retired versions with reason.
- [x] QA validates matched variant definitions and blind grading workflow; cross-model E explicitly optional and unavailable if not approved.

## Demonstration checkpoint

Run local scripted controls and show a reproducible blind grading report; no model spend needed.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), [follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md), CLAUDE.md and current handoff. This file authorizes no implementation, disruptive operation, model spend, network access, disclosure or push by itself. One bounded plan/slice per Claude Code session; use a single implementer with independent QA for infrastructure work, and the controlled variants only for approved experiments. Check the actual daily allowance and reserve at least 30% for QA, cleanup, recovery and handoff. Estimates are generated assistant/agent tokens including QA, not subscription quota or billed totals. Separate model trial caps from implementation allowance; split before work if insufficient.

Preserve accepted bank code, normal MVS/load modules/DASD and .NET demo data. Reuse existing staging, verification and evaluation tools; no shared writable disks, no production data, no speculative infrastructure. Do not execute agent-written code unless containment (including child processes, filesystem and network) is proved. Keep sensitive/hidden artifacts outside public Git; do not put unretired answers in commits, evidence or prompts. No test weakening, no retrospective result changes.

**Completion:** run the index common acceptance suite using approved isolated fixtures plus plan-specific checks and independent QA. Demonstrate both existing real 3270 and standalone browser banking workflows; keep the prior accepted deployment intact. Capture sanitized evidence in `docs/reviews/evidence/PLAN-29-acceptance.md`, record actual code/fixture/harness versions, approvals, results, unknowns, cleanup and known limitations; update relevant handoff/runbook and commit locally. A documentation-only plan or an inconclusive trial is not evidence that a functional experiment succeeded. If blocked, leave both demos working, record why, do not advance automatically. Push only when explicitly authorized.

## Starting references

- [Public follow-up findings](2026-12-31-follow-up-findings-blind-legacy-modernization.md)
- [Prior evaluation results](../../evaluation/RESULTS.md)
- [Harness and threat model](../../evaluation/README.md)
- [Plan 23 bounded trials](23-bounded-ai-comparison-trials.md)
- [Accepted banking comparison](../online/COMPARISON.md)
- [Handoff](../HANDOFF.md)
