# Plan 17: release evidence, checked without the mainframe — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | f6fdce6, tested as part of 6b8d124 |
| New | scripts/release.py, scripts/offline.py, docs/releases/ |
| Installed | nothing on MVS |

## Criteria
| Criterion | Result |
|---|---|
| Exact source and checksums; a corrupted golden master and secrets are found | tests/unit/test_release.py; first manifest: docs/releases/2026-12-30.json |
| Offline checks run in the documented local runner | `uv run scripts/offline.py`; GitHub Actions is not enabled, it can cost money (owner's decision) |

## Evidence
- Plans 14 to 18 were tested together at 6b8d124: acceptance suite 39 of 39 (results/acceptance/20261230-203609), all nine recovery scenarios 117 of 117 checks, demonstration 27 screens as expected.
- No golden master changed.
- `release.py verify` passes for the first manifest.

## Independent QA
docs/qa/plan-17-18-review.md, passed. What a manifest cannot prove is listed in docs/releases/README.md.

## .NET readiness
PASS. The manifest names the commit, expected results and suites that the .NET version is measured against.
