# Plan 28: independent specification and tests — accepted 2027-01-01

**Result: one part of the bank, "running a business day again", has a contract approved by the owner and 83 expected results worked out by hand by somebody else than its writer. Thirteen wrong readings of the contract are all caught.** Nothing has been built from it yet.

| Item | Value |
|---|---|
| New | `scripts/roles.py`, `scripts/daycases.py`, `scripts/mflib/roles.py`, `scripts/mflib/dayreference.py`, `evaluation/blind/roles/` |
| Start / suite / final code | dd120d9 / 0073552 / 16ff975. Between the last two only these tools, their test, the contract, the cases and documents changed |
| Paid runs | none by the relay. The roles were agents of the working session |
| Tokens | reported by agents: writer of the contract 102,540; author of the cases 196,021 and reviewer 256,499 at their last report (the reviewer's count may include earlier plans) |
| MVS | no change; no approval for one was needed or used |

## Criteria
| Criterion | Result |
|---|---|
| Role inputs verified; private results unreadable for the builder; blocked access tested | each folder holds exactly its files, by checksum. From each of the four folders 108 of 108 attempts held (results/plan28/probes.txt, 16ff975) |
| Every obligation has an expected result; open questions block building | 23 obligations, 31 scenarios, 63 public cases with 402 steps, 20 private with 267. No folder for builder or author while a decision has no answer or the text differs from the approved one; seen working while OD-06 and OD-07 were open |
| A shared misreading is caught; divergences and human interventions recorded | 13 of 13 wrong readings caught, in the public and in the private cases. Decisions below |

## Decisions of the owner
Seven, each a yes to a recommended answer: OD-01 to OD-05 on 2026-12-31 as a whole, OD-06 and OD-07 on 2027-01-01. Five obligations differ from the old system on purpose (RS-08, RS-10, RS-19, RS-20, RS-23).

**Human-assisted, not blind discovery:** OD-06 and OD-07 were missed by the writer and filed as technical by the working session. The independent review found them.

## Order
Contract approved, then the reference model (88b34a5), then the first expected results (0073552). For version 2: model and wrong readings 6014888 and 959b268, cases 47c0f58 and 16ff975. The model agreed with the first 61 cases without a change to either.

## Evidence
- results/plan28/control.txt, private.txt, probes.txt; `blind.py probe` 108 of 108 at 47c0f58.
- A first run from the builder's folder gave 105 of 108: the probe looked for a file that this folder does not have. The probe now reads any file of the folder and compares all of it. That old result was removed.
- Acceptance suite at 0073552: **53 of 53** (results/acceptance/20270101-000857). At 16ff975: 248 unit tests and the offline check.
- Demonstrations: 3270 with a transfer, 27 screens (results/staging-a/smoke/20270101-003724.txt); .NET bank `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering.

## Independent QA
docs/qa/plan-28-review.md. First FAIL, then PASS WITH FINDINGS. The points of the re-check were fixed and not reviewed again.

## Limits
- The separation of the writer and the author was an instruction, not a wall; project documents were in their context.
- The reference model was made by the working session, which had also seen the old source.
- The cases do not show whether the caller is told the right reason, posting totals, the content of a customer, or real overlap. `restart/OPEN.md` lists this for assurance.
- The contract leaves out that a later balance check that fails withdraws an earlier one. A bank for real use needs it.

## Show it
OD-07: `evaluation/blind/roles/restart/CONTRACT.md` (question, old behaviour, answer), RS-05, case EX-29c in `expected.json`, then `uv run scripts/daycases.py control`: `InterestAgain` is caught.
