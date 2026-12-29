# Phase F QA review: modern implementations (2026-12-29)

Reviewer: restricted `qa` agent (read-only), at HEAD 94af8cf. Verdict: **PASS WITH FINDINGS** (0 critical, 0 high,
2 medium, 6 low, 2 informational).

Verified directly: all six implementations 10/10 with golden match from the reviewer's own runs
(results/banktest/<impl>/20261229-1319xx..1321xx); the comparison checks job order, highest RC, abends and every
report against the golden masters and the step exit codes against the cases; the local scheduler uses the MVS
chain plan and MAX_RC; exact decimal arithmetic in every language (no floats), half-up rounding, signed sub-cent
remainder; interest, statement, posting and validation figures recomputed by hand from REQUIREMENTS; strategy
claims (direct structure-preserving, semantic rule functions, architectural unit of work) confirmed in code; no
divergence in business behaviour between the six; no secrets or build output committed.

| Id | Sev | Finding | Resolution (c15c20b) |
|---|---|---|---|
| M1 | medium | evidence not marked dirty when modernization/ is modified; modcompare took any newest run | git_head checks modernization/; modcompare uses clean evidence only |
| M2 | medium | no test exercises EBCDIC vs ASCII collation | new case tests/banking/collation; ASCII-sort mutant passes the old 10 cases, fails it; golden master reviewed in docs/qa/collation-golden-review.md |
| L1 | low | crashed process (exit 1/2) counted as RC <= 4 | exit outside 0/4/8/12/16 is a failure |
| L2 | low | modcompare exit ignored failing cases | fixed |
| L3 | low | README table missed rust-semantic | fixed |
| L4 | low | overflow claim wrong for the direct translation | corrected |
| L5 | low | untested validation/calendar edges (V02 non-numeric, V04 zeros, Feb month end, CUSTOMER NOT FOUND, HIST(-n), ...) | open: recorded in HANDOFF |
| L6 | low | unreachable differences (tab vs space blank tests, Rust byte slicing) | open, informational |
| I1 | info | C#/Java/Rust are close ports of python-semantic; a shared misreading would spread | mitigated by MVS golden masters; noted in README |
| I2 | info | Java path hard-codes /opt/homebrew/opt/openjdk | accepted (keg-only JDK, approval A1) |

Not verified by QA: clean (from scratch) C# and Rust builds (would need deleting bin/obj/target); modcompare run
(blocked by the QA command guard).
