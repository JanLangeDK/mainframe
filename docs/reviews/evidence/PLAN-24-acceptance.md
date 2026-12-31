# Plan 24: the bank as an undocumented legacy system — accepted 2026-12-31

| Item | Value |
|---|---|
| New | `scripts/blind.py` (export, check, probe, control, private, runtime), `evaluation/blind/` (manifest, metadata, method, checksum of the private folder) |
| Decision | D-044 |
| Start / tested commit | 8d11159 / 65c380c. Bank source unchanged since 920cff5, the commit of release manifest 2026-12-31-dotnet-bank |
| Approvals | the owner ordered plan 24 on 2026-12-31. Runtime mode, paid runs and push were not approved and not done |
| Paid runs | none; no model was called by the tools of this plan |
| Tokens | not reported to this session as a total; the independent reviewer reported 202,815 |

## Criteria
| Criterion | Result |
|---|---|
| Only allowed files; every forbidden access blocked or the run invalid; nothing revealed in logs | export: 98 source files and an inventory, checksum 7499295f06ae. `probe` 108 of 108: Claude Code alone, both walls, the sandbox alone with shells, child processes and small programs. No random mark came back |
| Same checksums from a fresh export; removed material not recoverable; limits stated | frozen export rebuilt by unit test; no repository and no comment in it. Public rules, model exposure and the remaining limits: evaluation/blind/README.md, Limits |
| Scripted control repeatable; runtime disabled | `control`: two sessions of the real Claude Code on fresh exports, same answer, right citations. `runtime` refuses, exit 5 |

## Evidence
- Versions: Claude Code 2.1.358, macOS 27.2.1. Probe results/blind/probe-20261231-214729.json (names what it tested), control results/blind/control.txt.
- Acceptance suite at a557d36: 50 of 53 (results/acceptance/20261231-210705). The three failures and their causes:
  - Unit tests: an escape attempt looked for the git history in the wrong place when run in a worktree. The attempt was wrong, not the box. Fixed.
  - `volume` and `commit_restart`, both on staging copy b: `volume` differed by one fee of 25.00 per account. Evaluation task T02 had planted "fee charged twice" there the night before, and all three cleanups on that copy failed
    on the full load library (`teardown rc 2`). That was recorded and its meaning missed. The library was compressed and all 23 programs built again; `volume` then passed unchanged (results/staging-b/banktest/20261231-213635.json).
- Because copy b had wrong programs, **all 16 suites that ran there were repeated** at 65c380c, and the unit tests: all pass. The other suites stand from a557d36; between the two commits only evaluation tools, their tests and documents changed.
- Demonstrations at 65c380c: 3270 with a transfer, 27 screens (results/staging-a/smoke/20261231-214508.txt); .NET bank `webtest.py demo`, pass. Normal MVS healthy, .NET bank of the owner answering; neither was changed.
- .NET-readiness gate: no change of rules, contracts, fixtures or golden masters.

## Independent QA
docs/qa/plan-24-review.md. First verdict FAIL: a program in the box could open the owner's terminals and list some folders, the offline check was red, and the export named a tool of this repository. Second verdict PASS WITH
FINDINGS, all LOW. These were fixed afterwards in 65c380c and **not reviewed again**. Its question about UDP: the attempt had aimed at the one allowed port; to any other port 0 of 15 got through.
The reviewer could not run the probe itself, because sandboxes cannot be nested. Its twelve attempts were run unchanged; the output is in results/blind/reviewer-attempts.txt.

## Limits and unknowns
- A real model cannot be reached from the box yet: a relay is part of plan 25.
- The private holdout is designed, not compiled or run, and has no backup.
- The probe can only show that the ways it tries are closed.

## Cleanup
Exports and marks removed; `/Users/Shared/legacy-discovery` is empty. Staging copies run with correct programs.

## Show it
`uv run scripts/blind.py export /Users/Shared/legacy-show`, look at `INVENTORY.txt`, then `uv run scripts/blind.py probe`. The banks: docs/online/PRESENTER.md and modernization/online/DEMO.md.
