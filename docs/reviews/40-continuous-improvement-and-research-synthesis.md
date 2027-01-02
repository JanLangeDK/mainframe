# 40 — Continuous improvement and research synthesis

**Status:** Control slice accepted 2027-01-02 ([evidence](evidence/PLAN-40-acceptance.md)); empirical trial not run.  
**Phase:** P — [research protocol](phase-p-ai-native-process-research.md).  
**Dependencies:** 33–39 controls accepted; measured block required for model claims, otherwise report preparedness only.  
**Session estimate:** 7–10k combined generated tokens including independent QA and handoff (not a guaranteed quota); separately capped paid runs, only with new approval.

## Research question

Can an AI-enabled process learn from evidence and prior decisions without changing approved rules or compromising independent evaluation?

## Scope and comparison

One small synthetic decision/skill improvement cycle, followed by public-safe Phase P synthesis. Separate original baseline, retrospective evidence, proposed process/skill change, independent evaluation and human approval. Changed process evaluated on fresh holdouts; do not tune against hidden answers or change operational bank code.

## Work package

1. Pre-register retrospective protocol: inspect retired cases and failure categories, propose one measurable change, freeze new version and independently prepare untouched fresh cases.
2. Test rejected proposals cannot become active, version history/rollback remain readable, changes cannot access private holdout truth or modify judge.
3. Compare original/revised versions with matched budget/cases after separate approval if models needed; retire cases only after evaluation and curator sign-off. No automatic self-modification.
4. Produce docs/AI-NATIVE-PROCESS-RESEARCH.md summarising observed, judged, estimated and unavailable results, effect sizes/sample limits, cost scope, failure modes, transferable hypotheses and public deterministic reproduction. No private workplace content.

## Plan-specific acceptance and demonstration

- Scripted promotion/rejection/rollback and holdout-isolation tests pass; original process remains usable.
- Each published figure links to evidence and exact sample/scope; no unsupported generalisation. If only controls exist, state explicitly and list pending run approvals.
- Independent QA checks figures, claims, redaction and reproduction. Demonstrate before/after process trace and both unchanged banks.

Apply the Phase P common definition of done in full, record control and trial status separately, and stop at this plan or accepted sub-slice. No later plan, paid run or operational product change is authorized by this document.

## Why this matters beyond the lab

Controlled learning loop and defensible public research report, not a claim of enterprise-wide success.
