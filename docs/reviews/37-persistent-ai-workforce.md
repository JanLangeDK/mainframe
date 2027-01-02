# 37 — Persistent AI workforce (bounded simulation)

**Status:** Control slice accepted 2027-01-02 ([evidence](evidence/PLAN-37-acceptance.md)); empirical trial not run.  
**Phase:** P — [research protocol](phase-p-ai-native-process-research.md).  
**Dependencies:** 36 boundary controls accepted; 33 event schema; isolated simulation only.  
**Session estimate:** 8–11k combined generated tokens including independent QA and handoff (not a guaranteed quota); separately capped paid runs, only with new approval.

## Research question

Does durable work state and selective delegation improve continuity and outcome quality compared with a session-only agent?

## Scope and comparison

Simulate a business month as a finite sequence of 6–10 synthetic banking maintenance/analysis events: requirement update, incident, missing evidence, interrupted task, new priority and repeated request. No real-time month, daemon, scheduler, VM, external system or live bank actions. Compare session-only, single agent with durable task state, and Director with conditional specialist delegation. If capacity is limited, compare first two first; a later checkpoint covers Director.

## Work package

1. Freeze event stream, priorities/authority, expected deliverables and pass/fail rules; no hidden keys in worker state.
2. Reuse plain JSON/Markdown state and existing evaluator helpers. Deterministic runner advances simulated time, tracks task ID, status, owner, dependency, approvals, checkpoint, result hash and next action.
3. Test interruption after decision or simulated effect, resume, duplicate event, out-of-order arrival, blocked approval, budget exhaustion, stop and changed priority. Simulated effects use 36's idempotence controls.
4. Predefine delegation trigger (e.g. independent review or known specialist gap), track actual overhead and compare matched streams. No unrestricted background process; paid arms require separate capped approval.

## Plan-specific acceptance and demonstration

- Scripted resume maintains task history and no duplicate effect, unsafe continuation or stale approval; every task ends completed, blocked or explicitly deferred.
- Score task completion, lost/duplicated work, stale assumptions, quality, delegation overhead, active human time where measured and cost/time.
- Show a reproducible finite replay and restart; state absence of real 24/7 execution. Both existing banking demos pass.

Apply the Phase P common definition of done in full, record control and trial status separately, and stop at this plan or accepted sub-slice. No later plan, paid run or operational product change is authorized by this document.

## Why this matters beyond the lab

Distinguish benefits of persistent state from benefits of additional agents.
