# Plan 09: crash, capacity and recovery — accepted 2026-12-30

| Item | Value |
|---|---|
| Source | 15533b5 and fceb2a5 (test, RUNBOOK and logon helper after QA round 2) |
| MVS programs | new: OBRECT; changed: OBEXTR, OBSTAT, map OBSXFR; new jobs OBPENDX, OBPENDR, OBRECTL |
| Installed | staging copies a, b, c and the normal MVS (16:24; no reset needed) |
| Approval | the user, 2026-12-30: cancel a test user and force-stop Hercules on staging copy c only. The other systems were not touched |

## Adverse events
| Event | Kind | Result |
|---|---|---|
| TSO user cancelled just before and just after the write | genuine | request absent, or present; teller finishes under the same number |
| Hercules killed just after the write | genuine | request lost or kept, never twice |
| Hercules killed after confirmed transfers (3 runs) | genuine | everything confirmed 8 s or more before survived; in two of three runs the newest (up to 5 s old) were lost |
| Hercules killed as soon as MVS had BKPOST | genuine | no trace of the job; day restarted from its backup; posted once |
| Hercules killed right after a completed day | genuine | MVS had lost the completion; day restarted; posted once |
| Completed day examined, then with a lost master update | simulated | reconciles; the lost update is found (RC 8) |
| PENDING full (5,712 requests) | genuine | teller told, nothing lost, file enlarged; repair stopped halfway twice, nothing lost |
| Control record lost | simulated | nothing shown, recorded or extracted until repaired |

**Known limit, not closed by this plan:** a transfer shown as RECORDED can be lost if Hercules dies within about 10 seconds (after a power failure
possibly more). The procedure in the RUNBOOK covers it with the numbers the tellers wrote down. A shorter interval is a configuration change for the user
to decide (D-032).

## Evidence
- Recovery scenarios: plan-09-recovery.txt.
- New banking cases boundary and february: expected values by hand, passed on MVS and on six modern versions.
- Acceptance suite: 33 of 33 at 15533b5 (results/acceptance/20261230-155931). After fceb2a5 the parts it touches ran again: completed, full, concurrent, transfer demonstration.
- Demonstration: an interrupted request found again and a fresh transfer are part of every scenario. Transfer demonstration on a copy: 27 screens as expected. Normal MVS after installation: 9 screens as expected.
- First full run 30 of 33: one logon hung because the terminal never got the READY line; two later tests failed on the session it left. The logon helper
  now asks for the line again.

## Independent QA
Round 1 FAIL (four high findings in the repair procedures), round 2 PASS WITH FINDINGS, all handled: docs/qa/plan-09-review.md.

## .NET readiness
PASS. Batch contract unchanged. Carried forward: the scenarios and expected results in tests/online/EXPECTED.md. A modern version must confirm a transfer
only when it is safely stored, and never give out a number twice.
