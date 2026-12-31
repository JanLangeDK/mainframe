# Plan 21: requests and business day in .NET — accepted 2026-12-31

| Item | Value |
|---|---|
| New | deposit, withdrawal, transfer with check and confirmation; Bank.Operator: day, restart, publish, archive, access |

## Criteria
| Criterion | Result |
|---|---|
| Core workflows succeed in both with expected outcomes, also negative, duplicate, restart | cases 02 to 08 and 11 on both; eight clicks at once record one request; web and operator programs killed at any moment and continued |
| Independent start; batch contracts intact | as in plan 20; six batch versions 19 of 19 |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.
- Stops at every single save of a day and of a restart arrive at the result of a day without a stop (hidden cases of evaluation task T12, reference solution).

## Independent QA
docs/qa/plan-19A-review.md and docs/qa/plan-20-21A-review.md. Findings such as "Pending" shown before anything was recorded are fixed.
