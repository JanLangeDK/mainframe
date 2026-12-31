# Plan 19A: foundation of the .NET application — accepted 2026-12-31

| Item | Value |
|---|---|
| New | modernization/online: App, Driver, Web (start, health, stop); scripts/dotnetbank.py, webtest.py; `equivalence.py --impl dotnet` |
| Changed | the C# batch version got small openings for reuse; its command line and results are the same |
| Decision | D-041 |

## Criteria
| Criterion | Result |
|---|---|
| Batch versions pass; interfaces verified against frozen cases; no financial logic twice | 19 of 19 each; 194 of 194 steps; tests/unit/test_dotnet_boundaries.py refuses calculations outside the batch library |
| Host starts, answers, stops cleanly without MVS; c3270 baseline works; no new infrastructure | web tests `host`, also in a sandbox without access to MVS; walkthrough 27 screens; no package, no database, no service |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.
- Separate complete suite at 1c3f105 before the pages existed: 52 of 52 (results/acceptance/20261231-002319).

## Independent QA
docs/qa/plan-19A-review.md and docs/qa/plan-20-21A-review.md. Passed with findings, no HIGH. The important one: archiving before the first business day expired numbers; fixed, and a step of case 09 on both banks.
Open on purpose: F9 of the first review.
