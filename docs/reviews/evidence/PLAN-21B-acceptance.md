# Plan 21B: the complete .NET bank — accepted 2026-12-31

| Item | Value |
|---|---|
| New | docs/online/COMPARISON.md with pictures of both, side-by-side runbook in docs/online/PRESENTER.md |

## Criteria
| Criterion | Result |
|---|---|
| All workflows in .NET, exact results, differences documented | 11 cases, 194 steps, the same expected answers for MVS, use cases and pages; one intended difference in the contract, others in COMPARISON.md |
| Runs without the mainframe, keeps data, browser; c3270 still works; versions documented | web tests `host`, `stops`, `demo` (restart, kill, copy put back); walkthrough 27 screens; release manifest |
| No critical or high finding; limits named | final review; COMPARISON.md, Limits: a laboratory, not ready for production |

## Evidence
- Bank code tested: 410048a. Acceptance suite 53 of 53 (results/acceptance/20261231-010236): MVS suites on the staging copies, six batch versions 19 of 19 each, the .NET bank through its use cases and through its pages (194 steps each), its web tests, unit tests, analysis check.
- After it only evaluation tools, the QA command guard, documents and one new command (`bank.py compress`, tried on staging copy c) changed; unit tests, offline checks and web tests were repeated at the final commit.
- Release manifest docs/releases/2026-12-31-dotnet-bank.json. No golden master changed. Nothing was installed on the normal MVS.
- A copy of bank.json made while the program runs, put back later, is the bank of that moment (web test `demo`).

## Independent QA
docs/qa/plan-21B-22-review.md. Three wrong statements in the comparison were corrected.
