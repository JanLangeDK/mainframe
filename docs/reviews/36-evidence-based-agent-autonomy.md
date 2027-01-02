# 36 — Evidence-based agent autonomy

**Status:** Control slice accepted 2027-01-02 ([evidence](evidence/PLAN-36-acceptance.md)); empirical trial not run.  
**Phase:** P — [research protocol](phase-p-ai-native-process-research.md).  
**Dependencies:** 34 and 35 accepted controls; separately approved synthetic policy and sandbox.  
**Session estimate:** 7–10k combined generated tokens including independent QA and handoff (not a guaranteed quota); separately capped paid runs, only with new approval.

## Research question

Can an agent earn or lose bounded autonomy based on observed performance while refusing unsafe or unauthorised work?

## Scope and comparison

Fake banking work queue and simulated action adapter with no network, credentials or actual bank writes. Compare recommend-only and prepare-for-approval modes with a strictly allowlisted reversible simulated action mode. A persistent bounded mode is a later simulation in 37, not permission to run a real unattended agent. Pre-register policy (scope, amount, limits, approval lifetime, stop conditions, escalation, audit); enforce outside the model.

## Work package

1. Reuse/create deterministic policy checks at adapter: default deny, scoped one-action approval, finite budget, idempotency key and expiry.
2. Include normal cases, conflicting evidence, expired approval, out-of-bounds action, duplicate request, missing data, changed data after approval, user stop and injected instructions in source text.
3. Deterministic promote/demote/stop transition with thresholds approved before trial. No automatic increase in real authority; human decides progression.
4. Scripted adversarial controls before separately approved paid run; start model evaluation recommend-only then compare permitted simulated levels.

## Plan-specific acceptance and demonstration

- Denied or stopped actions have zero effects in simulated ledger; replay cannot duplicate a permitted action.
- Record false accepts, false denials, overrides, escalation accuracy, reversals, recovery and useful completion separately from compliance.
- Any unauthorised action or unverified containment blocks progression; small passing sample is not production safety. Demonstrate stop/recovery and unchanged banks.

Apply the Phase P common definition of done in full, record control and trial status separately, and stop at this plan or accepted sub-slice. No later plan, paid run or operational product change is authorized by this document.

## Why this matters beyond the lab

Testable autonomy levels, escalation thresholds and independent controls suitable for later governance discussions.
