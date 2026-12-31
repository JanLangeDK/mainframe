# Plan 21A: reports and operation in .NET — accepted 2026-12-31

| Item | Value |
|---|---|
| New | statement, rejected requests, reconciliation, batch status; walkthrough modernization/online/DEMO.md |

## Criteria
| Criterion | Result |
|---|---|
| Every report and operator control of the contract present, nothing silently missing | 17 of 17 rows, docs/online/COMPARISON.md; the review found one missing field (last active), added on the page and to case 03 on both |
| Values, rights, recovery match; both independently operable | cases 01, 03, 06, 07, 08; web test `demo` with the figures of tests/online/demo.json |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.
- A business day is started with a command, not with a button: a button would be a new right (D-038), which is the owner's decision.

## Independent QA
docs/qa/plan-19A-review.md and docs/qa/plan-20-21A-review.md.
