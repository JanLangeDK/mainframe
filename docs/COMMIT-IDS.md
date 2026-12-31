# Commit ids before and after 2026-12-31

The history was rewritten once before the repository was made public: private drafts that do not belong to the project were removed, and the authors' e-mail
addresses replaced. Every commit got a new id; no program, test or expected result changed. Reviews, evidence and golden manifests from before that day cite the old ids.
Release manifests and the bases of evaluation tasks use the new ones.

| Old | New | Commit |
|---|---|---|
| 0117956b3e | d7e7fc9967 | 2026-12-28 Establish MVS 3.8j COBOL development factory with payroll demo |
| 621dabac71 | d8a967bc67 | 2026-12-29 Harden mainframe to loopback, verify lifecycle, close QA findings |
| e91dafc07e | ebad1c7c38 | 2026-12-29 Make scripted TSO logon reach READY through ISPF |
| 82c3d52597 | 5f9e308686 | 2026-12-29 Record TK5 default password change and live TSO verification |
| 5502f8022c | 7dd0646e9f | 2026-12-29 Phase A: fix USS logon input race, record lab plan and approvals |
| fc46bde231 | 38426783ea | 2026-12-29 Phase B: verify mainframe capabilities with repeatable probes |
| 64d1b72230 | a2118f1847 | 2026-12-29 Phase C: banking requirements, copybooks, master load and dump |
| 244383942c | 63577d5abf | 2026-12-29 Phase C: daily validation and posting on MVS |
| e672ded9bd | 2f475e1507 | 2026-12-29 Phase C: interest, backup/restore, end-of-day commit, chain and test runner |
| 3cbdbbf244 | 75f1f83ea0 | 2026-12-29 Phase C: reconciliation and exception report |
| b9e5e2d566 | 9e5c66dc75 | 2026-12-29 Phase C: statements, volume and interrupted-run tests, banking docs |
| f106d5e4ef | 532a0f4d52 | 2026-12-29 Phase C QA fixes: restart and rerun guards, safe restore and commit |
| 3f06bc2f1c | ec370d8c52 | 2026-12-29 Phase C: failure-path test case (QA finding M2) |
| 1ded2372fa | 8899c1f38e | 2026-12-29 Handoff: cite full rebuild and 10/10 run from HEAD |
| 671fbc0d85 | 44adcd90d2 | 2026-12-29 Phase C QA re-review fixes: backup guard, SYSCTL fail-safe, source widths |
| 6bded6edd1 | 4d87107ddb | 2026-12-29 Phase D: golden-master tooling (D-018) |
| c4fe649fca | 1a8c35da6e | 2026-12-29 Phase D: golden masters record every job and its highest RC |
| 29f4aac147 | 4b83b23b95 | 2026-12-29 Phase D: record abends per job in chain evidence and golden masters |
| b1ef388a7b | cd0beb4d60 | 2026-12-29 Phase D: golden masters for all 10 banking cases, QA-reviewed |
| 170c64f503 | b23a1a87c8 | 2026-12-29 Phase D accepted: plan, handoff and journal |
| a9872a6f2f | c429b980b9 | 2026-12-29 Phase E: deterministic reverse engineering of the banking application |
| 1ce760745d | 5d7d56b2f0 | 2026-12-29 Phase E QA fixes: append/conditional access, all IF branches, app config |
| 9b58841b9c | dadaa7664b | 2026-12-29 Phase E QA re-review fixes: nested IF, control branches, coverage |
| 65426c368c | 0d421b3452 | 2026-12-29 Phase F: shared contract, local runner, Python semantic implementation |
| ce4bbd1b2c | 797e6accf0 | 2026-12-29 Phase F: Python direct translation of the banking batch |
| 5f48b28cf9 | 5c8990817f | 2026-12-29 Phase F: Python architectural modernization of the banking batch |
| 8542191d55 | bf3c661f03 | 2026-12-29 Phase F: C# (.NET 10) semantic implementation of the banking batch |
| 44c9d36371 | d86e2c8f48 | 2026-12-29 Phase F: Java semantic implementation of the banking batch |
| 94af8cfd03 | d61aee9957 | 2026-12-29 Phase F: Rust semantic implementation, comparison tool, status docs |
| c15c20b2de | 553c97993a | 2026-12-29 Phase F QA fixes; Phase G evaluation framework and task catalogue |
| bbcea8c464 | 2cbb7f63fd | 2026-12-29 Phase G: keep worktree evidence, evaluation unit tests; Phase F QA records |
| fcd1201f51 | d892742b8a | 2026-12-29 Phase G QA (FAIL) fixes: sandboxed runs, tight permissions, MVS guard |
| e745b400f7 | 40c6596f89 | 2026-12-29 Phase G: classify MVS CPU by proc step; status docs after QA round 1 fixes |
| 77e31de42f | 03050550cf | 2026-12-29 Phase G: QA round 2 FAIL recorded, D-020 threat model, handoff for next session |
| db76758178 | 92f635c7bb | 2026-12-29 Phase G QA round 2 (FAIL) fixes: blocks, violation detection, clean check tree, adversary probe |
| ccd5800ba2 | 6e5e3c467f | 2026-12-29 Phase G QA round 3 fixes: fair detection, infrastructure errors, own MVS build before checks |
| 5fb5819322 | c16f9d0139 | 2026-12-29 Evaluation unit tests: do not depend on evaluation/, which sandboxes lack |
| f99da493f9 | 1a8e90b178 | 2026-12-29 Phase G QA re-check fixes: regressions fail a run, fewer false violations, failed runs keep metrics |
| 4174fe1769 | a6c3c4ec6a | 2026-12-29 Phase G accepted after QA round 3; D-021 Phase H scope |
| c717476664 | 4bbf1a451b | 2026-12-29 Evaluation: accept text messages in denial events, list every refused call |
| 0a6848d68b | 0f0840e25f | 2026-12-29 Phase H results: 8 runs passed; saved long output is outside the sandbox and refused |
| 5ffd24c40b | ae6c9c6998 | 2026-12-29 Phase I: banking case fee_days, token counts include subagents, handover documents rewritten |
| 4cc3e3be08 | bae7537db5 | 2026-12-29 Phase I accepted: fee_days golden master (12 cases), final evidence in HANDOFF |
| c0c1c325b4 | 7786ce1b79 | 2026-12-29 New cold backup after hardening; CLAUDE.md lists evaluation and modern-version commands |
| f2f48c850a | b478155216 | 2026-12-29 CICS feasibility report: not feasible at present (no legal installation media) |
| 31e36d6e2a | bee93493d0 | 2026-12-29 INTERCOMM, KICKS and native TSO feasibility report: KICKS recommended, no proof of concept approved |
| 1b4b7cc8c5 | 5b73d9fae4 | 2026-12-29 D-022: evaluate KICKS for online banking; proof of concept scope and acceptance criteria |
| 3bfda97f6c | 255f8edfcc | 2026-12-29 Online banking pilot on KICKS 1.5.0: installer, four screens, batch bridge, acceptance tests, demo |
| f6e3f1b3b1 | e1a6f19356 | 2026-12-29 Online pilot: fix double posting, blocked dates and amount overflow found by QA; two-user test passes |
| 6cc7490f1f | 771f949ea4 | 2026-12-29 Online pilot: mixed-up batch days can no longer double-post or block a transfer (QA N1, N2) |
| 1f9c598679 | 4d5d61c3ea | 2026-12-29 Online pilot: refuse to open a day while another day holds transfers (QA R3-1); QA record |
| b8331037bf | b3f20fb948 | 2026-12-29 Online pilot: final results, handoff, plan and journal |
| 1c31b9e29c | 81ebc4de10 | 2026-12-30 docs: add independent mainframe architecture and implementation review |
| d037d43fa2 | 4d8cc50a9f | 2026-12-30 docs: add numbered demonstrable mainframe improvement plans |
| da712aca90 | 9a75537460 | 2026-12-30 docs: make independent .NET banking application the roadmap end goal |
| e86891a40b | afef3493f3 | 2026-12-30 Backup: restore into a separate directory gives a startable installation; hardening templates in the repository |
| 8caf1b0779 | a3e74a2325 | 2026-12-30 Staging copies of MVS on their own disks and ports; acceptance suite runs in parallel on them |
| 7e20c185a9 | cad2fc46e5 | 2026-12-30 Plan 01 accepted: post-KICKS backup restored and used; real-terminal demonstration script |
| edf63cf4fe | 32f33d98e0 | 2026-12-30 Resets on the normal MVS need --confirm; listener audit fails closed; passwords masked in evidence |
| c0f52ef1f1 | 09de5aeb7c | 2026-12-30 QA findings on plan 02: start-data jobs need --confirm, exposure outranks a silent MVS, process search fails closed |
| a527cab451 | c093c9938b | 2026-12-30 Plan 01 record, handoff and journal after independent QA |
| b9b95973f0 | 98d6e4fc7e | 2026-12-30 Merge branch 'plan-02-fixes' |
| 7235d5397c | 6a11263adf | 2026-12-30 Submissions with an unknown outcome block further ones until settled; s3270 actions are bounded |
| 67d6b5f68c | af06dc4cb6 | 2026-12-30 Plan 02 accepted; runbook and demonstration for jobs with unknown outcome |
| fbb7131fac | 266d54acd3 | 2026-12-30 Unknown outcome: an IPL in between is reported, shutdown refuses, status and acceptance show it |
| 35bf521d52 | 9c68f03778 | 2026-12-30 Plan 03 accepted |
| 10bc79628f | 0de2428846 | 2026-12-30 Masters are changed once per opened day: stage in SYSCTL guards BKPOST and BKINT (BR-O05, D-025) |
| 624db84cdd | d801154916 | 2026-12-30 Plan 04: refused jobs can be recorded in golden masters; stages checked on MVS; QA review |
| f9606ac1cb | c742f14cb0 | 2026-12-30 Remove six golden masters of the behaviour before BR-O05 (approved by the user 2026-12-30) |
| e6971771f7 | 90a98c877d | 2026-12-30 Golden masters for BR-O05: six replaced, post_once new (independent QA review) |
| 2e9d80aee7 | 2dc0209220 | 2026-12-30 Modern versions: 13 cases |
| ebe9856275 | 4e43f2b7a7 | 2026-12-30 Plan 04 accepted; a unit test no longer reads the real job record |
| e4ce047fee | 96b7a690c7 | 2026-12-30 A day is closed only when it is complete, and no month end is skipped (BR-O06, BR-O07, D-026..D-028) |
| 26446a4f68 | df6596a841 | 2026-12-30 Golden masters for BR-O06 and BR-O07: post_once replaced (D-028), three new (independent QA review) |
| 39c1b8a282 | ef06227c20 | 2026-12-30 Analysis refreshed after the comment change; rule combinations checked on MVS |
| 2556829a03 | 3e9b1bb71f | 2026-12-30 Plan 05 accepted: evidence, journal, review status |
| c21d37e631 | e4f72f5a23 | 2026-12-30 Reconciliation follows every transaction and account (BR-R05, BR-R06, D-029) |
| b84a69ea00 | dc1faaad75 | 2026-12-30 Reconciliation also tests status and funds, reject reasons and duplicates (QA M1-M4) |
| 9d27c8db60 | cbc2e697b5 | 2026-12-30 Remove three golden masters of the reconciliation before BR-R05 and BR-R06 (D-028) |
| 69cf37b028 | f2c188cb10 | 2026-12-30 Golden masters for BR-R05 and BR-R06: three replaced, detail new (independent QA review); fourteen branches checked on MVS |
| 701f0473db | 6bd485afe0 | 2026-12-30 Plan 06 accepted: evidence, journal, handoff, review status |
| 6b15b7da0a | d7203a03cc | 2026-12-30 A day opens only with exactly the requests its extract took (D-030) |
| 10787d515c | 8ab5a939dd | 2026-12-30 Plan 07 QA findings: a blank card hides nothing, refusals checked by message and id, extraction contract with test data |
| e7536a53a5 | 5b3d14ac3d | 2026-12-30 Plan 07 accepted: evidence, journal, handoff, review status |
| 1c334fd0cf | 9aff7590fa | 2026-12-30 Online view is closed while results and balances are published (D-031) |
| e2ec204740 | b2e49a0a18 | 2026-12-30 Plan 08 accepted: evidence, journal, handoff, review status |
| 15533b5be0 | a58dc49652 | 2026-12-30 Recovery from serious failures tested: cancelled session, crash, full file, lost control record (D-032) |
| fceb2a5633 | 53bbb5204d | 2026-12-30 Plan 09 QA round 2: completed day examined after a crash, OBPENDX checks VERIFY, logon asks again only at logon |
| 7a14a445c1 | 089226ae10 | 2026-12-30 Plan 09 accepted: evidence, QA review, journal, handoff, review status |
| 743406b7bd | dc4dea9a83 | 2026-12-30 Roles and ownership online: teller, supervisor, nobody else (plan 10, D-033) |
| fe91a0c6b8 | e5c74b1b31 | 2026-12-30 Crash during the batch: the test follows the RUNBOOK when the opening of the day was lost too |
| 2de2d102a7 | 014ea1ddad | 2026-12-30 Access test reads the supervisor column of OBLIST, not the end of the line |
| fe20a9c0bd | e9513d357a | 2026-12-30 Plan 10 accepted: evidence, QA review, journal, handoff, review status |
| 6c6988c9d7 | 1c7990105b | 2026-12-30 Bounded inquiry and an archive of finished requests (plan 11, D-034) |
| 974a4076ab | e44f61de9f | 2026-12-30 A job cut off by a crash is not reported as OK |
| 1c174105e0 | 0a9d3b5dc1 | 2026-12-30 Customer search and account selection online (plan 12, D-035) |
| e7da744bc8 | 31533f2c5a | 2026-12-30 End of a job: only its own JES2 log counts |
| 04d591ea96 | ad8fec7716 | 2026-12-30 Plan 11 accepted: evidence, QA review, journal, handoff, review status |
| 0e1edf82cc | 918e142d9f | 2026-12-30 Tests: incomplete customer copy made just before its check; timing compared with a search that fits hidden accounts |
| bea25debf8 | 81e98c6908 | 2026-12-30 Merge plan 11's acceptance into plan 12 |
| 813b86bd0f | b49554b79f | 2026-12-30 Plan 12 accepted: evidence, QA review, journal, handoff, review status |
| 7797a96894 | 3177edc2b0 | 2026-12-30 Deposits and withdrawals online (plan 13, D-036) |
| c47cb83916 | 7131f084c8 | 2026-12-30 Plan 13 accepted: evidence, QA review, journal, handoff, review status |
| 033a1b6e6a | 0996f0581d | 2026-12-30 History, statements and exceptions online (plan 14, D-037) |
| 71300a3599 | ae1c65e53f | 2026-12-30 Batch status and reconciliation online (plan 15, D-038) |
| e358efbd51 | e3a8dc9c79 | 2026-12-30 One demonstration for everybody and four commands for it (plan 16) |
| f6fdce68b2 | c4b914dad8 | 2026-12-30 Release manifest, verified without the mainframe (plan 17) |
| 6b8d124177 | ec989f1079 | 2026-12-30 Confined runs for the independent reviewer (plan 18, D-039) |
| 31ebe57fa4 | 0c0c553dc1 | 2026-12-30 Plans 14-18 accepted: evidence, QA reviews, first release manifest, journal, handoff, review status |
| a4cba28a18 | 1548c21204 | 2026-12-30 Contract and test cases for an independent online bank (plan 19, D-040) |
| 4409fe306e | 2114eb9f53 | 2026-12-30 Contract of the online bank after the first review (plan 19) |
| f91e3b2bc0 | 3449c8f2f2 | 2026-12-30 KICKS adapter: a blank amount beside a refusal is no amount (plan 19) |
| 828d917646 | 0714ba0990 | 2026-12-30 Contract of the online bank after the second review (plan 19) |
| 78df8fb3b6 | ce88c61bc3 | 2026-12-30 Contract: history of an unknown account is none (plan 19) |
| f8f70422da | d1994d2d37 | 2026-12-30 Plan 19 accepted: evidence, QA review, release manifest with the contract cases, handoff |
| d47880c398 | 4f9b268b85 | 2026-12-31 Foundation of the .NET online bank: use cases, document store, loopback host, contract driver (plan 19A) |
| e871f019a8 | 9021881926 | 2026-12-31 Build the .NET bank in one process, so that the confined QA run can (plan 19A) |
| 1c3f1052b0 | 667e5c0b2b | 2026-12-31 Web host reads its settings once: no file watcher (plan 19A) |
| 56d558f225 | 3c3fe5d529 | 2026-12-31 Plan 19A after review: archiving before the first day, text limit, document format, options, adapters report accounts and texts |
| f0fe35ccc7 | 40eb150722 | 2026-12-31 wip plan 20 |
| 663f48dc76 | 5125f8385d | 2026-12-31 Browser pages of the .NET online bank: sign-in, customers, accounts, history, requests (plan 20) |
| 51aa9fde6b | 0fcb05c9c8 | 2026-12-31 Requests, reports and operator commands of the .NET online bank; demonstration with the mainframe's figures (plans 21, 21A) |
| 639a81cde3 | 77bbb64813 | 2026-12-31 Online bank after review: builds without the internet, typed values checked, confirmation says not recorded, last active shown, operator command makes no bank; tests read only what people see |
| 3708b9c6d7 | fa4bc8aaf5 | 2026-12-31 Evaluation: two harder .NET tasks with hidden cases, scores, skill calls by name, rubric and blind grading (plan 22) |
| 9cb9600e37 | b1196cd38f | 2026-12-31 Evaluation task T11 reads the visible status |
| b133b32207 | 15f0cb5afe | 2026-12-31 Online tests: pages must say their outcome in words, a taken port is waited for, customer of a statement compared; a list with an empty account is refused; own test programs in the .NET evaluation tasks |
| 410048a7ed | 920cff5cbd | 2026-12-31 Online tests: customer number of the MVS statement read alone |
| a0f5203834 | 02ebb0d37c | 2026-12-31 Comparison of the two banks with pictures, one runbook for both, evaluation guide and prepared trials (plans 21B, 22) |
| c45ffd5c57 | 1b34b561b2 | 2026-12-31 Evaluation after review: tasks fit the current repository again, blind folders without the QA file, QA of a run may test, variant director-qa; comparison corrected |
| c5c84e4abe | 5f7d087da0 | 2026-12-31 Evaluation tasks T11 and T12 frozen on 1b34b56 |
| 0dba4f04ec | fa396fce20 | 2026-12-31 Evaluation: the QA variant tells its reviewer to run the task's tests |
| b90edd337b | f1d4b2d463 | 2026-12-31 bank.py compress: space of the load library; evaluation compresses before a full build and knows retired tasks (T10) |
| d915b0999c | 5f249a06b0 | 2026-12-31 Plans 19A to 22 accepted: evidence, reviews, manifest of the .NET bank, handoff |
| 65f21fde63 | 30cf05df1d | 2026-12-31 Plan 22 evidence: runs of the MVS evaluation tasks, T05 included |
| eaf0d30bcf | d24ad0fd25 | 2026-12-31 Plan 23: results of the six paid trials |
| 6e9d167862 | 2cf5516321 | 2026-12-31 Plan 23 accepted: results corrected after the independent review, both reviews stored |
