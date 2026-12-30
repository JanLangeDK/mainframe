# QA review of seven golden candidates after BR-O05 (2026-12-30)

Reviewer: restricted `qa` agent (read-only, no MVS jobs submitted). Worktree branch plan-04 at f9606ac. Candidates in results/golden-candidates, all captured from MVS runs at commit f9606ac. Previous masters read from 624db84.

**Verdict: ACCEPT case `collation`, digest `811a7ba41282b3706765eb14f5bef116184b5f7d0d7c863884d18ff6e2c5da34`.**
**Verdict: ACCEPT case `posting`, digest `7dd4f618cb3db7536e9453f9120bdf75a1c19a96e42a5fde91da06dc7288895e`.**
**Verdict: ACCEPT case `validation`, digest `6c8e90b0ad90b737198cbf8822e1646d3cc3f6fcfb0c6c7f7aae706a63934112`.**
**Verdict: ACCEPT case `volume_restart`, digest `88acaf580947d49faa613548003ec7d759c1644088d606e88800227a78b6e4d1`.**
**Verdict: ACCEPT case `restart`, digest `e9139ad650058209da032e19dc08bbcb48fa088a7709f1edee3d16ddd235f19b`.**
**Verdict: ACCEPT case `failures`, digest `ca75fb5e7400c0be32847428b157753164a5c28ba86633866fe89c0475256371`.**
**Verdict: ACCEPT case `post_once`, digest `305a0dbf975041ccb00fdbe4c541305ee1767c3a7df1696013f596afdf02ade0`.**

The digests were computed here with `shasum -a 256` on each manifest.json. Overall: PASS WITH FINDINGS; none blocks acceptance.

## Method
- The figures below were recomputed from REQUIREMENTS.md, the transaction files and the base masters. I had already seen the expected files and cases.py, so this is a recomputation, not a blind derivation.
- For `volume_restart` I wrote a separate awk model of BR-P01..P05, BR-I01/I02 and R1. It uses no project code.
- All 62 report files were hashed. Every hash equals its manifest entry and the raw report in results/staging-{a,b,c}/jobs.

## Hand calculation
Base: 1001 C 1,500.00, limit 500.00; 1002 S 25,000.00 at 2.5 %; 2001 C 50.00, limit 1,000.00; 3001 C frozen 1,000.00. Sum 27,550.00.

**restart (20270101, not month end)**
- DEP 100.00 to 1001: 1,500.00 -> 1,600.00. Posted 1, history 1, credits 100.00, debits 0.00.
- 1002: 25,000 x 0.025 / 365 = 1.7123287.. -> 1.712329 (R1). Accrued 1, nothing capitalised.
- Second BKPOST refused, then the start data is loaded over the masters. After = 27,550.00; expected 27,550.00 + 100.00 = 27,650.00. R01 FAIL, R02 and R03 PASS, RC 8.
- After BKREST and one posting: 27,650.00, all PASS. Dump: 1001 1,600.00; 1002 accrual 1.712329 (once, not 3.424658).

**post_once (same input)**
- Nine refusals (BKPOST 6, BKINT 3), one posting, one interest run. The result must equal `restart` after its restart: 27,550.00 + 100.00 = 27,650.00, 1001 1,600.00, 1002 accrual 1.712329, one DEP record.
- A second posting would give 1,700.00 and a second interest run 3.424658; the final dump excludes both.
- WORK.HIST still holds the DEP after the refused second BKPOST (09-BKHLIST), so nothing was deleted.

**failures**
- Dates: 20000229 valid (divisible by 400), 20280229 valid (by 4), 20290229 invalid, 21000229 invalid (by 100, not 400): RC 16.
- 20270131 (month end): DEP 100.00. 1002 accrues 1.712329, INT 1.71 (R2), discarded 1.712329 - 1.71 = +0.002329. Credits 100.00 + 1.71 = 101.71.
- Start data reloaded: after 27,550.00, expected 27,651.71: R01 FAIL, R02 and R03 PASS.
- Statements then: 1001 closes 1,600.00, master 1,500.00; 1002 closes 25,001.71, master 25,000.00. Two BR-S02 lines, FAIL, RC 8.
- After the restart: 27,550.00 + 101.71 = 27,651.71 = 1,600.00 + 25,001.71 + 50.00 + 1,000.00. All PASS, 4 statements.
- 20270201, BKPOST skipped, BKINT refused: history and control files are still those of 20270131. 27,651.71 + 101.71 = 27,753.42, not 27,651.71: R01 FAIL. Valid 0, posted 1: R02 FAIL. Old control dates: R03 FAIL. R04 is 0.002329 from the old interest control file.
- 20270201 restarted: no movements, 27,651.71, all PASS.
- 20270202, BKINT skipped: interest control file dated 20270201, so only R03 FAIL. Restarted: all PASS.

**posting**
- Valid amount: the 17 amounts add up to 55,955.02.
- Rejected 7: P03 for T2 (2,300.00 > 2,200.00), T10 (24,000.01 > 24,000.00), T17 (0.01 > 0.00); P01 for T6, T7; P02 for T8, T9. Posted 10.
- Credits 200 + 1,000 + 24,000 + 100 = 25,300.00. Debits 2,000 + 25 + 100 + 1,000 + 24,000 + 1,100 + 25 + 10 + 20 + 995 = 29,275.00. Fees 2; the second crossing of 2001 (T15) has no fee.
- Balances: 1001 23,575.00; 1002 0.00; 2001 -1,000.00; 3001 1,000.00. Sum: 27,550.00 + 25,300.00 - 29,275.00 = 23,575.00 = 23,575.00 + 0.00 - 1,000.00 + 1,000.00.

**validation**
- Read 16, valid 3 (100.00 + 1,000.00 + 50,000.00 = 51,100.00), rejected 13.
- 1001: 1,500.00 + 100.00 - 1,000.00 = 600.00; 50,000.00 > 1,100.00: P03. Exceptions 13 + 1 = 14.
- Record 16 is a duplicate with a bad type: V03, the first failing rule.

**collation**
- Read 7, valid 1 (100.00), rejected 6, all V07. EBCDIC order: AA, A0, A1, Z0, 10, 90.

**volume_restart (own model)**
- Read 5,000, valid amount 14,042,953.00, posted 4,302, rejected 698 (P01 122, P02 369, P03 207), history 5,076, fees 6.
- Credits 5,505,038.97, debits 2,713,133.59, before 2,912,842.10, after 5,704,747.48, accrued 65.
- Balance and both accruals of all 200 accounts equal the dump: 0 mismatches.

## Job order, RC and abends
| Case | Jobs | Highest RC other than 0 | Same as case.json |
|---|---|---|---|
| collation | 4 | none | yes |
| posting | 5 | none | yes |
| validation | 4 | none | yes |
| volume_restart | 11 | job 3 BKPOST abend SD37 (intended), job 4 BKPOST 16 | yes |
| restart | 15 | job 4 BKPOST 16, job 7 BKREC 8 | yes |
| failures | 39 | jobs 3, 4 BKVAL 16; 8 BKPOST 16; 11 BKREC 8; 12 BKSTM 8; 22 BKINT 16; 23, 33 BKREC 8 | yes |
| post_once | 18 | BKPOST 16: jobs 1, 3, 5, 8, 12, 15; BKINT 16: jobs 6, 11, 16 | yes |

Restart chains run BKREST, BKPOST, BKINT, BKREC, (BKSTM at month end), BKEXC, BKCOMIT, as BR-O01 and BR-O03 require.

## Reports checked against the previous masters
| Case | Reports | Difference from 624db84 | Explanation |
|---|---|---|---|
| collation | 3 | all byte-identical | BKBKUP added: BKPOST needs an opened day |
| posting | 4 | all byte-identical | same |
| validation | 3 | all byte-identical | same |
| volume_restart | 6 | all byte-identical; also identical to the accepted `volume` master | refused second BKPOST added |
| restart | 11 | 9 identical; 07-BKREC changed; 06-BKLOADM new; old 04-BKPOST gone | after 27,750.00 (posted twice) -> 27,550.00 (reloaded); second BKPOST now refused |
| failures | 28 | 24 identical; 11-BKREC, 12-BKSTM, 23-BKREC changed; 10-BKLOADM new; old 08-BKPOST and 21-BKINT gone | see below |
| post_once | 7 | new case | each report byte-identical to the matching `restart` report |

Changed lines in failures:
- 11-BKREC: after 27,751.71 -> 27,550.00.
- 12-BKSTM: master of 1001 1,700.00 -> 1,500.00, and a new difference line for 1002 (25,000.00).
- 23-BKREC: discarded 0.000000 -> 0.002329, because the refused BKINT no longer replaces the old control file.

## Run evidence
- Source runs: staging-a/banktest/20261230-120945.json, staging-b/banktest/20261230-121004.json, staging-c/banktest/20261230-120942.json. All seven cases: commit f9606ac without `-dirty`, `problems: []`, `ok: true`, every check `match: true`.
- Step messages (IEF142I, IEF272I, IEF450I) of the three runs were counted. Codes other than 0000 are only those in the table above. The one abend is SD37 in BKPOST job 8305.
- Skipped steps: CLEAN, POST/INT and DONE of the 13 refused jobs, and DONE after the abend. No other step was skipped.
- No IKF message in any job of these runs.
- All 13 refusals print a BKCTL reason that fits the stage, for example job 8432: `BKCTL POST     20270101 REFUSED: OUT OF ORDER OR ALREADY RUN: SEE BR-O05`, stage POSTED; job 8306 the same at stage POSTING.
- Unit tests in the worktree: 141 run, OK.

## Findings (none blocks acceptance)
1. Low: a refused job is frozen only as RC 16 without a report. The refusal reason and the stage are on SYSOUT and not in the golden master, so a refusal for the wrong reason would still pass.
2. Low: `failures` has no BKDUMP. The accruals of 20270201 and 20270202 (1.712446 a day by hand: 25,001.71 x 0.025 / 365) appear in no report of this case.
3. Low: in `restart` and `failures` the start data is loaded after the refused BKPOST, so these two cases do not show that the refusal left the masters unchanged. `post_once` does.
4. Low: the manifest field `source` names the temporary worktree. The files remain in the main repository's results/ (symlink), but the recorded path will stop working when the worktree is removed.
5. Low: BKCTL and BKORULE were compiled on the three staging systems at 11:41, before commit 10bc796 (11:46). In the listings I checked the start of BKCTL (staging-c) and the stage lines of both programs (all three); they match the commit. Only IKF4072I warnings (known benign) in the two staging-c listings.

## Not verified
- That the other load modules on the staging disks (BKPOST, BKINT, BKREC and others) were built from f9606ac: no compile job for them is in the staging evidence. Their sources did not change in plan 04.
- The compiler warnings of the other programs rebuilt at 11:41 (RC 4 for most).
- `volume_restart` 09-BKEXC line by line: only its totals per reason and its identity with the previous master.
- The state of the masters right after the SD37 abend: no report shows it.
- No MVS regression was run (read-only assignment), and the six modern versions were not run here.
- The user's approval to remove the old masters: known only from the assignment and the message of commit f9606ac.
