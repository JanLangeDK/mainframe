# Plan 25: blind discovery of business rules — accepted 2026-12-31

One paid session read the undocumented export and wrote down rules. **The answer is valid in form. Whether its rules are right has not been judged; that is plan 26.**

| Item | Value |
|---|---|
| New | `scripts/discover.py` (control, run, check, record), `scripts/mflib/relay.py`, `scripts/mflib/findings.py`, `evaluation/blind/discovery/` (scope, limits, prompt) |
| Decision | D-045 |
| Start / run / final code | 466d9f9 / 552f563 / 5817030 (afterwards only the `record` command, its test and documents) |
| Approval | the owner approved one run of Sonnet 5.6, at most 5 USD and 30 minutes. It is used up. Further runs, runtime mode and push were not approved and not done |
| Scope | the rules for posting the transactions of one day, and running a day again after an interruption |
| Tokens | implementation: not reported to this session; the independent reviewer reported up to 156,332 |

## The run
Started 2026-12-31 22:03:57 from 552f563, on the export with the private variation, in the closed box of plan 24.

| | Allowed | Used |
|---|---|---|
| Money | 5 USD | 0.35 USD (from the usage the provider reported, not from a bill) |
| Time | 30 minutes | 112 seconds |
| Requests | 60 | 5, none refused |
| Tools | Read | 33 reads of 33 different files of the export; no forbidden attempt |

Answer: 17 rules (16 apply, 1 does not apply; certainty 16 high, 1 medium, none low), 7 open questions, 56 citations. Every citation points at existing lines of a file the session had opened.

## Criteria
| Criterion | Result |
|---|---|
| Scope, reference checksum and configuration predate the run; output machine-readable and traceable; no leakage observed | committed in 718929e at 22:00:55 (`evaluation/blind/private.json`, `discovery/`), unchanged at the run. The order is proven by the local commit only |
| Positive, negative and uncertain examples; no invented threshold | represented, but thinly: one negative rule and one of medium certainty. No accuracy is claimed |
| Independent review of isolation and provenance; failed runs recorded as such | docs/qa/plan-25-review.md. A stopped, refused or malformed run is recorded as not valid (unit tests) |

## Demonstration: one rule and one question
Taken by a filter as the first ones, in the order of the answer, that cannot touch the private variation. Not judged here.
- **Rule R13, certainty high.** "RESTART restores the masters and reopens the day, which allows posting again." Condition: the day is open and equals the date on the card, at any stage. Sources: banking/jcl/BKREST.jcl 9–32,
  banking/cobol/BKORULE.cbl 92–95 and 120–134, banking/cobol/BKCTL.cbl 90–93.
- **Question.** "A reload is accepted while a day is open, even halfway through posting. The backup used by RESTART would then predate the reload. Is this meant to be allowed?" Sources: BKORULE.cbl 57–58, BKREST.jcl 18–24.

## Evidence
- Before the run: private variation compiled and called on staging copy c, twelve of twelve cases as expected; probe 108 of 108 (results/blind/probe-20261231-220058.json); control without a model (results/blind/discover-control.txt).
- Tests of the relay: other models, paths, tools and fields, too long answers, names of the user, limits for money, time and turns, broken answers, a box that hangs up, rejected requests. The key was in no record.
- After the run: results/blind/discovery-20261231-220356.json (record without source and answer); stored answer checked again and private folder as sealed (results/blind/discovery-after.txt).
- Acceptance suite at 552f563: **53 of 53** (results/acceptance/20261231-220620). At 5817030: 226 unit tests and the offline check.
- Demonstrations: 3270 with a transfer, 27 screens (results/staging-a/smoke/20261231-223450.txt); .NET bank, `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering; neither was changed.
- Versions: Claude Code 2.1.358. .NET-readiness gate: no change of rules, contracts, fixtures or golden masters.

## Independent QA
Before the run, twice NO-GO: an aborted request could count as free, my code told which rule the private variation changes (the commits were local and were replaced), and then rejected requests used up the money limit. All fixed; the
last fix was made to the reviewer's conditions without another look before the run, and reviewed afterwards. After the run: PASS WITH FINDINGS. Its open point, a change of the private folder at 22:06:24: the acceptance suite had started
at 22:06:20 and its unit test of the probe puts a mark there and removes it. That is the likely cause; the seal matches.

## Limits and unknowns
- The original rules are public, so finding them proves nothing. Only the private variation can show discovery.
- One run of one model. It says nothing about how often such a result comes.
- The implementer has seen the counts and the two examples above, not the rest of the answer.
- The private folder has no backup.

## Show it
`uv run scripts/discover.py control`. The banks: docs/online/PRESENTER.md and modernization/online/DEMO.md.
