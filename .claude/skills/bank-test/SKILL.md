---
name: bank-test
description: Test the online bank - offline tests, then the 3270 scenarios on a staging copy of MVS, never on the user's data.
argument-hint: "[SCENARIO ...] | all"
---
1. `uv run python -m unittest discover -s tests/unit`
2. `all`: `uv run scripts/acceptance.py`. Otherwise `uv run scripts/staging.py run onlinetest.py $ARGUMENTS` (names: `uv run scripts/onlinetest.py --help`).
   Workflow cases of the contract for new versions: `uv run scripts/staging.py run equivalence.py [CASE]`.
   A copy that is down: report it; starting one needs the user's approval.
3. Report passed and failed checks with the evidence path. A failure is real until proven otherwise: never change an expected value to make a test pass.
