# QA review of golden candidate: collation (2026-12-29)

Reviewer: restricted `qa` agent (read-only). Candidate results/golden-candidates/collation, captured from MVS run
results/banktest/20261229-133447.json (jobs 2462-2464) at commit c15c20b.

**Verdict: ACCEPT case `collation`, digest `ba7b618768f60a80eec0cfdfadd414f7dcda2eb863ca3d81bde09fdcb2c3fd2c`.**

- All 21 report lines derived independently from transactions.txt, tests/banking/base and REQUIREMENTS (BR-V01..V08,
  BR-E01 with EBCDIC code page 037: AA=C1C1 < A0=C1F0 < A1=C1F1 < Z0=E9F0 < 10=F1F0 < 90=F9F0), including the
  BKPOST report that has no hand-made expected file (1 posted, 1 history record, credits 100.00).
- Job order BKVAL, BKPOST, BKEXC; highest RC 0, no abends (IEFACTRT, IEF142I; no NOT EXECUTED/IKF9/ABEND/JCL ERROR).
- Candidate reports byte-identical to the raw MVS reports; manifest digest and per-file hashes verified with shasum.
- An ASCII or byte-order sort would put the digit ids first and fail line 2 of the BKEXC report.

Low findings (coverage, open): no id containing a space, a single reason code and no equal ids in this case (other
cases cover reason order and the sequence tie-break), no lowercase ids; the case was motivated by Phase F QA M2
(docs/qa/phase-f-review.md).
