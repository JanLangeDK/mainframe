# PAYROLL analysis

**Input** `EMPIN` (UT-S, 80-byte cards; copybook `EMPREC`):
| Bytes | Field | PIC | Notes |
|---|---|---|---|
| 1-6 | EMP-ID | X(6) | must be NUMERIC and ≠ 000000 |
| 7-26 | EMP-NAME | X(20) | must not be all spaces |
| 27-35 | EMP-SALARY-X / EMP-SALARY | X(9) / 9(7)V99 | implied 2 decimals; NUMERIC, > 0, ≤ 99,999.99 |
| 36-80 | filler | X(45) | ignored |

**Output** `RPTOUT` (80-byte lines): 2 header lines, one detail or reject line per input record (input order),
3 count lines, 3 amount lines, `END OF REPORT`.

**Rules** (VALIDATE-PARA, first failing rule wins, in this order): invalid ID → name missing → salary not numeric →
salary not positive → salary exceeds limit.
**Arithmetic** (ACCEPT-PARA): `ANNUAL = MONTHLY * 12` (exact, S9(7)V99 COMP-3);
`PENSION = ANNUAL * 0.075 ROUNDED` (half-up to cents, S9(6)V99 COMP-3). Totals are sums of the rounded per-employee
values (S9(11)V99 COMP-3), not a rounding of summed raw values.
**Bounds**: validation guarantees annual ≤ 1,199,999.88 and pension ≤ 89,999.99, so no high-order truncation.
**Compiler warnings** (RC 4): IKF4072I ×2 (paragraphs end in conditional statements — benign);
IKF5011I at listing card 117 (source line 110) (MONTHLY 9(7)V99 → ZZ,ZZ9.99; bounded by the ≤ 99,999.99 rule).
**Dependencies**: copybook EMPREC; proc SYS2.PROCLIB(COBUCLG); runtime SYS1.COBLIB; DDs EMPIN, RPTOUT, SYSOUT.
**Edge semantics**: a blank card is a record (rejected as invalid ID); an empty file gives zero counts/totals.
