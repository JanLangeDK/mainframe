# Plan 19: contract and test cases for an independent online bank — accepted 2026-12-30

| Item | Value |
|---|---|
| Tested source | 828d917; after it only one line of the contract text and documents |
| New | modernization/online/CONTRACT.md, tests/equivalence/v1 (11 cases), scripts/equivalence.py, scripts/kicksbank.py |
| Installed | nothing on MVS; the programs of plans 14 to 18 are unchanged |
| Decision | D-040. The user approved the contract and the cases, not yet the application |

## Criteria
| Criterion | Result |
|---|---|
| Every accepted capability has a use case and versioned, reviewed expected outcomes | 17 rows in the contract, each with rule, legacy source, use case, reusable code and cases; tests/unit/test_equivalence.py fails when one of them is missing or does not exist |
| Fixtures verified against actual KICKS | all 11 cases as expected through 3270 and batch jobs; the reviewer repeated six of them on a clean snapshot |
| No unapproved change or omission | reviewed in four rounds; one intended difference: the old day may stay visible until publishing is finished |
| Demonstration and six batch versions still pass | suite 50 of 50; walkthrough 27 screens as expected; `uv run scripts/equivalence.py --show` prints the table of expected answers |
| No web implementation | none |

## Evidence
- Acceptance suite 50 of 50 at 828d917: results/acceptance/20261230-225216. Walkthrough: results/staging-a/smoke/20261230-232052.txt.
- Release manifest docs/releases/2026-12-30-plan-19.json, with the checksums of the cases.
- No golden master or earlier expected value changed. The recovery scenarios were not repeated: no program, job or recovery script changed since 6b8d124.

## Independent QA
docs/qa/plan-19-review.md.
Open (LOW): beside a refusal the KICKS adapter reports a blank customer as the next caption; no case looks at it and it could only cause a false failure.

## .NET readiness
See the verdict in the QA review. Plan 19A, the first code, needs the owner's approval.
