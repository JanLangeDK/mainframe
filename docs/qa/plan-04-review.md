# QA review of plan 04, posting guard (2026-12-30)

Reviewer: restricted `qa` agent (read-only), at commit 10bc796. **Verdict: PASS WITH FINDINGS.** This is not yet the review of the new golden
masters: no candidates exist until the old ones are removed.

| Finding | State |
|---|---|
| F1 high: golden.py cannot record a refused job (RC 16, no report) | fixed, unit test added |
| F2 medium: BKCOMIT accepts a day at any stage | older than this plan; requirement text corrected; plan 05 |
| F3 medium: blank stage, INTEREST, RESTORE, empty SYSCTL untested | run on staging copy c: 10 of 10 refused (docs/reviews/evidence/plan-04-stages.txt). Two jobs at once: by reading only (SYSCTL DISP=OLD) |
| F4 low: BKSTM rewrites the statement opening balance and has no guard | plan 05 |
| F5 low: RUNBOOK, HANDOFF | updated |
| L1-L3 low: DONE trusts the RC; blank date on a hand-written BKREST card; missing report after a skipped step | L2 to plan 05; L1, L3 accepted (the scripts report both) |

Hand recomputation of restart, failures and post_once agrees with every expected file. The six modern versions agree with the contract.

## Golden masters that differ (old reports compared with the new MVS reports)
| Case | Difference | Replacement justified |
|---|---|---|
| collation, posting, validation | BKBKUP job added; all reports identical | yes |
| volume_restart | refused second BKPOST added; all reports identical | yes |
| restart | second BKPOST refused; BKLOADM added; BKREC balances after 27,750.00 -> 27,550.00 | yes |
| failures | second BKPOST and one BKINT refused; BKLOADM added; one line in each of two BKREC reports, two lines in BKSTM | yes |
