# Follow-up findings — blind legacy discovery and AI engineering experiments

**Date:** 2026-12-31  
**Source baseline:** public repository at `67260feb70867e9f5b7ecb44a6a101f38d31df48`.  
**Status:** Proposed next phase; no experiments run and no new outcomes claimed.  
**Context:** Follow-up to the [independent architecture review](2026-12-30-independent-architecture-review.md) and discussion of the published modernization article. Two practitioner questions prompted this review: when does a single agent perform as well as a team, and how can we establish requirements when the only surviving specification is COBOL? No personal comment text or contact details are needed in this public report.

## 1. What is established already

- Plans 01–23 (including 19A, 21A, 21B; 26 packages) are recorded accepted in [HANDOFF](../HANDOFF.md) and [plan evidence](evidence/). Preserve that working baseline; the new phase is experimental, not a replacement for it.
- Both the MVS/KICKS bank and independent .NET bank are tested against 11 common online workflows / 194 steps; the six independent batch implementations passed 19 cases each in the final 53/53 acceptance run. The two test scopes must not be conflated. See [comparison](../online/COMPARISON.md), [21B acceptance](evidence/PLAN-21B-acceptance.md) and the [release manifest](../releases/2026-12-31-dotnet-bank.json).
- Expected outcomes are derived from specified requirements rather than copied from either implementation's output. QA is separate, but the historical exercise began with known requirements, not an unknown production system.
- Phase H: eight completed runs (four tasks, each with a single agent or director-led team); both variants passed all four. Team estimated cost $4.06 vs $1.08 (3.8x); generated tokens 135,872 vs 23,252 (5.8x). The team reported additional gaps; no skill calls were made despite the skills being available.
- Plan 23: six runs, five finished, one delegated run timed out before QA. All left-behind programs passed hidden checks; one director run identified four additional confirmed findings where the single agent identified none. The plain director used QA on its own; partial unblinding, ambiguous requirement and harness timeout issues limit inference. See [evaluation results](../../evaluation/RESULTS.md) and [plan 23 acceptance](evidence/PLAN-23-acceptance.md). These are small, descriptive experiments, not statistically conclusive evidence.

## 2. New findings and priorities

| ID | Finding | Consequence | Recommendation |
|---|---|---|---|
| F24-1 | Requirements were available in the original exercise. Real estates may lack them. | Existing parity evidence does not establish independent rule recovery. | Concealed-source-only discovery, then independently compare recovered rules against a pre-frozen truth set. |
| F24-2 | Repository and original specifications are public. Model training exposure and prior sessions cannot be ruled out. | Simply deleting files or Git history cannot establish a genuinely unseen system. | Fresh sessions and allowlisted exports; block repository/web access, use new private synthetic variations/holdouts, report residual contamination. Do not claim proof of novelty. |
| F24-3 | Same-model agents may share misconceptions; observed legacy behavior may itself be defective. | Matching two implementations may reproduce an incorrect rule. | Split discovery, specification, implementation and assurance; distinguish observed, intended, ambiguous and defective behavior; independently derive test oracles and resolve conflicts with the human owner. |
| F24-4 | Existing evaluation tasks did not discriminate functional correctness; known permission, timing and grading weaknesses remain. | Cost and extra findings cannot establish a general advantage of delegation or skills. | Repair controls, introduce discriminating tasks, measure actual skill usage, grade blindly and repeat matched trials with capped spending. |
| F24-5 | No systematic measure of discovery recall, hallucination and defect detection exists. | Good narrative explanations may mask omissions and unsupported assertions. | Rule atom catalog, citation validation, precision/recall, ambiguity handling and mutation/fault-injection controls. |
| F24-6 | A full second modernization from concealed requirements would be a stronger test, but large and costly. | A single-day full rebuild risks superficial evidence or breaking the demo. | Start with one end-to-end capability, extend by approved independently accepted slices, compare against holdouts and retain both accepted banks. |

## 3. Experiment architecture and guardrails

```mermaid
flowchart TD
    O[Owner and reference curator] --> H[Sealed reference rules and expected cases]
    O --> X[Allowlisted legacy export and isolated staging runtime]
    X --> D[Discovery session A]
    D --> S[Specification and test-design session B]
    S --> A[Human approval of explicit contract and uncertainties]
    A --> I[Independent implementation session C]
    I --> Q[Assurance session D / deterministic checker]
    H --> Q
    Q --> R[Sanitized measurements and limitations]
    Q --> O
```

Discovery, specification and implementation receive only their authorized inputs, never the evaluator-only oracle or existing modern implementation. The owner/curator and checker may access reference material; reviewers and graders receive only what their roles require. Use separate fresh contexts, filesystem identities or tested containment where needed, no remote access or tools that bypass it. Existing harness command allowlists are not a security sandbox for arbitrary agent-written executable code: do not run it with access to host files, credentials, Keychain, normal MVS or the public repository. If proven confinement is not practical, use non-executing tasks only and mark execution-dependent work blocked. No model provider substitution or paid runs without separate approval. Keep hidden inputs, answers, variant assignment, mutation recipes and raw model logs outside the public Git repository; publish aggregate metrics, reproducible public examples and sanitized evidence only. Distinguish the existing public-reference experiment from fresh private variants, and state limits to blindness.

## 4. Proposed next phase

Plans 24–32 in the [index](00-improvement-plan-index.md) implement the findings in order. All plans are proposed; no new model charges, deployment changes, third-party access, or experiment execution are approved by this document. The original source and both demonstrations remain intact. Production security, deployment, new languages, cloud infrastructure and new banking features remain outside this phase.

Success means a repeatable, honestly scoped experiment with evidence about discovery, defect detection, uncertainty, quality, cost and preservation of agreed behavior—not a claim that AI can automatically modernize arbitrary undocumented enterprise systems.
