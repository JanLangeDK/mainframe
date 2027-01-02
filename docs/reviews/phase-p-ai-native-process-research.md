# Phase P — AI-native process transformation research protocol

**Proposed 2027-01-02.** Plans 33–40 extend the research programme, not the banking products. Plan 32 is already accepted. Read [the numbered index](00-improvement-plan-index.md), [the blind modernization report](../BLIND-MODERNIZATION.md), the current handoff and repository safety rules. The question is whether a redesigned way of working improves outcomes versus simply adding AI to the existing process.

## Invariants and decision boundaries

- Use only the public mainframe lab and newly created synthetic data; no real workplace information, proprietary process documents, employment data, procurement data, or cross-repository imports. Do not fetch any other repo for this experiment. Do not publish private evaluator material, credentials or raw transcripts.
- Preserve the accepted MVS/KICKS bank, standalone .NET browser bank, six batch implementations, contracts, fixtures and demos. No new banking feature, new dependencies, external service, Docker/Kubernetes, platform deployment, database, new runtime or actual 24/7 execution. Do not change the normal MVS or live .NET data. Use the existing staging rules and isolated worktrees; verify rollback, no shared writable DASD. Experiment code lives under evaluation/process/ and narrow supporting scripts/tests as needed, not in production bank paths.
- Apply the [Phase O confinement rules](00-improvement-plan-index.md#phase-o-execution-gate--applies-to-2432): prove network/filesystem isolation including child processes before executing model-written code; if unavailable, keep experiments non-executing and report the blocker. Simulated actions are not bank or external actions. No real privileged or autonomous action. Approval rules in CLAUDE.md and mainframe safety rules remain in force.
- Every paid model block requires a new owner decision on model IDs, task/variant count, per-run and total spend/token cap, wall-time cap, retries/stop policy and data boundary. No old approval carries forward. Plan creation, test preparation or a Claude Code kickoff is not approval for paid evaluation, deployment, destructive reset or a later push. Keep model work finite; no daemon/scheduling.

## Experiment contract and daily slices

For each plan, prepare a small runnable **control slice first**, with a pre-registered hypothesis, treatment(s), control arm, exact starting commit or input hashes, task family, assignment/order, identical definition of done, scoring rubric, exclusion/failure/timeout handling, budget, planned sample and stopping rule. Freeze the protocol and reference before paid runs. Reuse the existing evaluation infrastructure where justified; avoid redesigning it wholesale. Store public method, schema and scripted fixtures in evaluation/process/; private unretired variants, expected answers, seeds and logs stay in a fresh evaluator-only location outside the repository. Never expose an answer key to an arm, grader that should be blind, or later measured session. Independent reference and QA roles must be isolated as far as the harness can enforce; disclose shared model families, context/instruction-only separation, prior exposure and human involvement.

Use matched difficulty, comparable permissions, model version, input boundaries and compute limits; vary only the treatment under investigation. Randomise or counterbalance assignment/order before outcomes. Use fresh equivalent variants per repetition and separate contexts. Avoid tuning on an active holdout; record invalid runs and failures, not just successes. One pilot block tests feasibility only; a claim of repeatability needs fresh repetitions. If a valid human control is unavailable, state that explicitly; do not pretend scripted or AI-simulated work is a measured human baseline.

Each plan's generated-token range is a planning estimate including QA, not a subscription guarantee. Reserve at least 30% of available session capacity for tests, rollback, review and evidence. No mandatory paid run is included in a daily control slice; a paid matched block is a separately approved, daily-sized checkpoint with its own acceptance and cost. Split a plan *before* implementing if capacity is inadequate; each sub-slice must independently preserve the demos and be reproducible. Stop on high/critical findings, failed containment, unapproved spend or threatened reserve. Do not weaken existing tests or replace expected outputs with implementation outputs.

## Common measures

Record when applicable: pass/fail and quality by requirement; missed or falsely asserted rules; unsafe decisions; escalation precision/recall; explicit authority; overrides; handovers; rework; task completion; model IDs and reported input/output/cache tokens and estimated inference cost; actual human active time when measured; elapsed and waiting time; orchestration/infrastructure costs where known; run status, exact scope and evidence. For each value record measured, judged, estimated, simulated, or unavailable, and source. Report sample sizes, denominators, limitations and failed/incomplete runs. Do not infer enterprise savings, ROI, human productivity, or superiority of teams from a small pilot. A cost of one build is not total transformation cost.

## Definition of done and demonstrability

1. Read-only preflight: verify current HEAD, worktree, handoff, health, available usage and prior evidence. Any baseline drift is a blocker until reconciled. Record the current test/deployment identities.
2. Implement only the selected numbered control slice; deterministic positive and negative checks must pass. Separate measures from acceptance criteria. Any model experiment pending approval is explicitly marked not run.
3. Run existing offline checks and common acceptance suite from the index using approved isolated fixtures (including all batch equivalents and online workflows). Independently review plan-specific tests and verify no product/contract or operational drift. Actual c3270 transfer demo on staging, independent .NET browser demo on isolated data, normal MVS health and normal .NET bank ready; if unsafe or unavailable, mark blocked, not accepted. No reset of the working demo. Use concise evidence, not huge logs.
4. Save an acceptance record as docs/reviews/evidence/PLAN-XX-acceptance.md only after evidence exists; include exact tested commit, protocol/hash, control results, status of real runs, costs/usage with unavailable fields, QA verdict, demonstrations, no-change/rollback record, limitations and next proposed checkpoint. Update handoff and index truthfully, local commit only unless explicitly approved. No auto-start of next plan.

Use two independent status fields: **engineering/control slice** (proposed / accepted / blocked) and **empirical trial** (not run / pilot / completed for declared scope / inconclusive / blocked). Acceptance of a harness/control does not validate its hypothesis. An inconclusive trial is a legitimate result; no fabricated benchmark. Subsequent control work may proceed only after predecessor controls are accepted and the owner explicitly selects it, without implying any outstanding trial succeeded.

## Programme

- [33 — AI-native process redesign](33-ai-native-process-redesign.md)
- [34 — Human decision optimisation](34-human-decision-optimisation.md)
- [35 — Institutional knowledge discovery](35-institutional-knowledge-discovery.md)
- [36 — Evidence-based agent autonomy](36-evidence-based-agent-autonomy.md)
- [37 — Persistent AI workforce (bounded simulation)](37-persistent-ai-workforce.md)
- [38 — Reusable organisational skills](38-reusable-organisational-skills.md)
- [39 — End-to-end transformation economics](39-end-to-end-transformation-economics.md)
- [40 — Continuous improvement and research synthesis](40-continuous-improvement-and-research-synthesis.md)

The final synthesis in 40 states what was learned, what remains untested and what should be repeated. All transfer to enterprise processes remains a hypothesis until validated in an authorised setting.
