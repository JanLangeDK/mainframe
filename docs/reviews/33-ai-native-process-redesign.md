# 33 — AI-native process redesign

**Status (2027-01-02):** closed. Control slices accepted ([evidence](evidence/PLAN-33-acceptance.md)); empirical trial stopped after one of three blocks and two tries of harder tasks: no difference shown ([results](../../evaluation/process/RESULTS.md)).  
**Phase:** P — [research protocol](phase-p-ai-native-process-research.md).  
**Dependencies:** 32 accepted; common Phase P gate; fresh task pack and owner-approved scope.  
**Session estimate:** 7–10k combined generated tokens including independent QA and handoff (not a guaranteed quota); separately capped paid runs, only with new approval.

## Research question

Does redesigning the process around AI and human decisions improve end-to-end delivery compared with adding AI to the existing process?

## Scope and comparison

One small new synthetic banking change request (e.g. conditional fee or validation rule), with ambiguity and independently defined outcomes. It must not be a retired evaluation task. Compare:
- A: conventional requirements → design → implementation → test → acceptance with a real consenting human baseline only if someone actually performs it under comparable constraints. Otherwise record human baseline unavailable. An AI executing a conventional sequence is an AI proxy, not a human benchmark.
- B: AI assistance within the same conventional gates.
- C: AI-native outcome → discovery → necessary owner decisions → implementation and independent acceptance, removing unnecessary handovers but preserving quality and authority.
Use equivalent fresh variants, same difficulty, inputs, budget, oracle and definition of done; counterbalance assignment/order. If A is unavailable, compare B and C only.

## Work package

1. Register the task family, treatments, hypotheses (including null hypothesis), measures, assignment order, inclusion rules, timeout/failure handling and run caps before results.
2. Build scripted rehearsals of each workflow and shared event schema: start, work, wait, handover, decision request/response, review, rework, finish. Record human active time separately from wall time.
3. Seal fresh reference and hidden cases; their author does not participate in measured implementation. Add checks for missing/duplicate handovers, false completion and wrong requirement interpretation.
4. Produce a process map, event trace and scorecard with unavailable values instead of invented measurements. One first balanced real-model block is optional only after separate authorization; additional blocks are separate daily checkpoints.

## Plan-specific acceptance and demonstration

- All scripted controls: correct outcome passes, wrong outcome fails; each arm has the same acceptance oracle, explicit completion/failure trace.
- Record cycle time, observed human minutes, model tokens/cost as reported, handovers, decision count, rework and quality. Do not compare human or AI productivity from simulated time.
- Report prepared, pilot completed or blocked; no causal claim from one run. Demonstrate the flow traces and both unchanged banks.

Apply the Phase P common definition of done in full, record control and trial status separately, and stop at this plan or accepted sub-slice. No later plan, paid run or operational product change is authorized by this document.

## Why this matters beyond the lab

A reproducible way to compare existing and redesigned processes, without implying any real organisation's savings.
