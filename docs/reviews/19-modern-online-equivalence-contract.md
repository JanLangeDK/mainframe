# 19 — Online modernization equivalence contract

| Field | Value |
|---|---|
| Phase | M |
| Status | Accepted 2026-12-30: [evidence](evidence/PLAN-19-acceptance.md) |
| Prerequisites | All mainframe Plans 01–18 individually accepted and demonstrable; explicit approval for Phase M |
| Session budget target | 7–10k generated tokens, subject to actual available usage |
| Review traceability | Review §§9,14 Phase M. |

## Objective

Freeze the externally observable reference contract for the complete independent .NET banking application after all mainframe improvements. No new application implementation begins before this acceptance gate.

## Bounded implementation scope

1. Verify acceptance of every mainframe plan, then freeze the reviewed source/deployment versions, sanitized evidence, fixture IDs and approved business requirements. Create a capability and traceability matrix for all final accepted workflows: authorization, customer search/detail, account inquiry, deposits, withdrawals, transfers, pending/posted/rejected status, retry, history, interest/fees, statements, exceptions, day processing/status, reconciliation and restart. Record the legacy rule/source, inputs, outputs, error behavior and independently calculated expected result; map to reusable existing C# semantic batch functionality. Do not scope new legacy features into the comparison.
2. Create versioned synthetic workflow fixtures and independent expected outcomes, including partial-failure semantics and unavoidable intentional differences. Use the existing test runner and actual s3270 evidence; do not modernize every screen or language simultaneously.
3. Verify contract expectations against actual MVS/3270 execution; document required semantics and intentional differences. Define user-visible capability coverage, semantic normalization of generated IDs, exact financial equivalence, recovery and authorization. The future .NET system must run independently (no dependency on live MVS, JES2, KICKS, DASD or s3270); use a browser UI and own synthetic file-backed data. Use the existing batch CLI contract and avoid copying legacy defects.
4. No new UI, database, cloud, container or service dependency in this plan.

## Plan-specific acceptance criteria

- [x] Every required accepted legacy capability maps to a .NET use case and versioned independently reviewed expected outcomes; fixtures are verified against actual KICKS behavior. No unapproved business semantics change or feature omission.
- [x] Existing mainframe demo and all six modern batch equivalents still pass; QA approves final reference baseline and the modernization readiness gate. No web application implementation in this plan.

## Demonstration checkpoint

Run the existing 3270 walkthrough and show the corresponding expected outcome table/fixture verification.

## Common execution contract

Follow [00 — Execution guide](00-improvement-plan-index.md), the review, CLAUDE.md and the current handoff. This file authorizes no implementation, disruptive operation, paid run or push by itself. One plan per Claude Code session; use a single implementer and independent QA unless the task needs a specialist. Confirm the current baseline before changing anything. Use synthetic, isolated datasets and do not expose credentials.

**Budget:** the estimate below is a target for generated assistant/agent tokens including QA, not an actual daily quota or a total billed-token prediction. Read only the referenced files initially; script execution and log parsing must be deterministic. Check remaining usage with the operator at the start; reserve at least 30% for verification, recovery and handoff. If the estimate will exceed remaining usage, split into a smaller approved, end-to-end working slice before starting. Never leave the demonstration deployment half-updated or accept an unverified change to meet a token target.

**Completion:** run the common acceptance suite from the index plus the plan-specific checks, demonstrate through the existing 3270 workflow with the added capability, restore the normal ready-for-demo state, write a sanitized evidence manifest and QA verdict, update the handoff and relevant runbook, and make a local commit. Push only when explicitly authorized. If blocked or if QA fails, restore the last accepted deployable code/data state and document the blocker. Do not start the next plan automatically.

## Starting references

- [Modern contract](../../modernization/banking/CONTRACT.md)
- [Modernization README](../../modernization/banking/README.md)
- [Online demo](../online/DEMO.md)
- [Independent review](2026-12-30-independent-architecture-review.md)
