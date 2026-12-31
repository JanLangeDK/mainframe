# 21B — Complete .NET banking application acceptance

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-31: [evidence](evidence/PLAN-21B-acceptance.md) |
| Prerequisites | 21A |
| Session budget target | 7–10k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14; explicit .NET end goal in Plan 00 |

## Objective

Accept the independent .NET application as the complete modern version of the improved mainframe banking application and deliver a side-by-side demonstration.

## Bounded implementation scope

1. Review the Plan 19 capability and rule traceability matrix against actual implemented MVS and .NET workflows. Close only necessary acceptance gaps within scope; split a new bounded slice before implementation if a missing substantial feature would exceed the budget.
2. Execute identical synthetic scenario fixtures against two independently initialized deployments through s3270 and browser/application automation. Compare semantic outcomes: authorization, account/customer data, opening/posted/pending/closing balances, deposit/withdrawal/transfer, rejection, idempotency, interest, fees, statements, history, reconciliation and restart. Normalize generated identifiers by approved mapping, not by weakening money/error assertions.
3. Prove independent .NET operation with MVS connectivity intentionally absent, without shutting down the live mainframe unless explicitly approved. Test .NET start, stop, persistence across restart, approved demo reset, backup/restore or equivalent recovery of local synthetic files. Confirm the application contains no hidden 3270/JCL dependencies; the unchanged MVS app must separately start and work.
4. Run the final common suites, produce a capability comparison, sanitized evidence manifests, screenshots of both actual interfaces, simple launch instructions, and a single presentation runbook. Independent QA verifies both. No production-readiness claim, database or hosting changes.

## Plan-specific acceptance criteria

- [x] All required accepted mainframe banking workflows are implemented and independently validated in .NET; exact financial results, status and recovery guarantees match the approved contract, with any intentional differences explicitly reviewed and documented.
- [x] Modern app runs without the mainframe, preserves data after restart and is demonstrable using its local browser UI; the legacy application remains demonstrable through c3270. Both deployments have documented accepted versions and reproducible synthetic inputs.
- [x] Final evidence shows no critical/high integrity findings or unexplained parity differences; release documentation identifies the limits of the laboratory.

## Demonstration checkpoint

Run one complete banking business day independently in the two applications, compare the account movements and reconciliation, and demonstrate that .NET remains usable without any mainframe connection.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the budget estimate is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate the existing 3270 workflow and the new .NET capability side by side whenever applicable, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Plan 19](19-modern-online-equivalence-contract.md)
- [Plan 19A](19A-dotnet-application-foundation.md)
- [Mainframe demonstration](../online/DEMO.md)
- [Plan 16](16-repeatable-demonstration-and-skills.md)
- [Plan 17](17-release-evidence-and-offline-ci.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
