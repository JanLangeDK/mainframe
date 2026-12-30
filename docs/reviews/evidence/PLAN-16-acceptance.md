# Plan 16: one demonstration for everybody — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | e358efb, tested as part of 6b8d124 |
| New | docs/online/PRESENTER.md, scenario `demo`, skills bank-status, bank-demo, bank-test, bank-day, ten pictures |
| Installed | staging copies a, b, c and the normal MVS |

## Criteria
| Criterion | Result |
|---|---|
| Two controlled runs with the same expected outcome, no COBOL or JCL edited | scenario `demo` plays the presenter's steps twice from fresh data: 1001 1,474.50, 1002 25,102.22, 2001 50.00, 3001 1,000.00 |
| Skills resolve to tested commands and ask before a reset | tests/unit/test_skills.py; reset needs `--confirm` on the normal MVS |

## Evidence
- Plans 14 to 18 were tested together at 6b8d124: acceptance suite 39 of 39 (results/acceptance/20261230-203609), all nine recovery scenarios 117 of 117 checks, demonstration 27 screens as expected.
- No golden master changed.
- The pictures were taken from a staging copy with synthetic data.

## Independent QA
docs/qa/plan-14-16-review.md, three rounds, passed.
Open: the steps were run by automation. No person has yet been watched doing the 15 minutes by hand; the owner should do it once before an audience.

## .NET readiness
PASS. tests/online/demo.json is the end-to-end case for the .NET version, with amounts derived by hand.
