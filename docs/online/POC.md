# KICKS proof of concept: scope and acceptance criteria (D-022)

Approved by the user 2026-12-29 for installation and a minimal proof of concept only. Results: see the end of this file.

## Scope
Four screens (menu, account inquiry, transfer request, transfer confirmation or error) as CICS-style COBOL and BMS maps
under KICKS 1.5.0, with synthetic data in their own datasets (`HERC02.OBANK.*`). The existing batch programs validate
and post. The existing banking application and its datasets (`HERC02.BANK.*`) are not modified.

## Acceptance criteria
| Id | Criterion |
|---|---|
| A01 | Application starts and every screen can be reached and left through s3270 |
| A02 | Valid account inquiry shows the posted balance and pending transfers separately |
| A03 | Invalid account inquiry is refused with a message |
| A04 | A valid transfer creates exactly one pending record and changes no balance |
| A05 | An invalid transfer creates no record |
| A06 | A resubmitted request (same request id) does not create a second record |
| A07 | Two independent terminal sessions submit concurrently: no record lost or duplicated |
| A08 | An abend before the write leaves no record |
| A09 | An abend after the write leaves exactly one record, and the user can find out which case applies |
| A10 | Pending records survive logoff and logon |
| A11 | The existing batch validates and posts the pending transfers; rejected ones stay traceable with their reason |
| A12 | An interrupted batch is restarted, and repeated batch execution posts nothing twice |
| A13 | Online and batch use of the same file at the same time fails safely, without damage |
| A14 | Balances equal expected results calculated independently of the programs |
| A15 | The existing banking and payroll regression suites still pass |

## Stop conditions
KICKS does not install cleanly; the licence prevents the use; existing functions are damaged; concurrent submissions
lose or duplicate records; transaction integrity or recovery cannot be shown; QA has unresolved critical findings;
unexpected system modifications or additional licensed software are needed.
