# Common acceptance of plan 33 (second slice) and plans 34 to 40 — 2027-01-02

One run for all eight slices: they change only the experiment tools, and neither bank.

| Check | Commit | Result |
|---|---|---|
| Acceptance suite on staging copies a, b and c | 7d07539 | **53 of 53** (results/acceptance/20270102-161139) |
| Controls of all eight plans, 36 rehearsals, sealed cases, offline check | e9dda9f | all as they must be (results/phase-p/controls.txt, private.txt) |
| 29 deliberate faults, one line each, checksums renewed first | before e9dda9f | each found by a control. The first round found 21 of 24: two controls were added, one superfluous condition removed |
| Real 3270 with a transfer and a completed day, staging copy a | e9dda9f | 27 screens as expected (results/phase-p/smoke.txt) |
| Independent .NET bank on its own data, `webtest.py demo` | e9dda9f | pass (results/phase-p/web.txt) |
| Normal MVS | | healthy, 31 listeners, none open to the outside, no job with unknown outcome; only display commands were sent |
| The owner's .NET bank | | answers |

**The suite ran before the last repairs.** Between 7d07539 and e9dda9f only evaluation/process, its scripts and unit tests and documents changed; unit tests and the offline check passed again at e9dda9f. Afterwards only documents changed.

**Unchanged** (`git diff --name-only main`): both banks, six batch versions, contracts, fixtures, golden masters, configuration. No dependency, service, schedule or background program.

**One older file was damaged and repaired on the way:** a new unit test replaced tests/unit/test_skills.py of plan 16. The reviewer found it; it is back unchanged. A comparison with main shows no other replaced or deleted file.

Rollback: `git revert` of the commits. The sealed folders decisions-1, knowledge-1 and skills-1 may stay; the older checksum in evaluation/blind/private.json would then not match.
