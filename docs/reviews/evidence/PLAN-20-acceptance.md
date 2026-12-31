# Plan 20: inquiry in the browser — accepted 2026-12-31

| Item | Value |
|---|---|
| New | pages for sign-in, customers, accounts, history, requests; `equivalence.py --impl web` plays the cases through the pages |
| Decision | D-042: users are chosen, not proven |

## Criteria
| Criterion | Result |
|---|---|
| Same inquiries, equal results; unauthorised access refused | cases 01, 03, 09, 10, 11 on MVS and through the pages; web tests ask for foreign accounts and numbers by address |
| Both start and can be shown; .NET without the mainframe | docs/online/PRESENTER.md; confined runs of `pages` and `web` |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.

## Independent QA
docs/qa/plan-19A-review.md and docs/qa/plan-20-21A-review.md. First verdict FAIL: a clean checkout took a package from the internet. Fixed (one project setting), and a test now names any package. Second verdict: passed with findings, closed since.
