# INTERCOMM, KICKS and native TSO for online banking: feasibility (2026-12-29)

Discovery only: read-only print jobs, console displays and manuals. Nothing was installed, started or changed, and no
installation media was downloaded. IBM CICS is covered in [CICS-FEASIBILITY.md](CICS-FEASIBILITY.md).

## 1. Executive summary

**Recommendation: KICKS for the online screens, with the existing COBOL batch still doing the posting.** Status:
proof of concept approved and built (D-022, docs/online/POC.md).

| Option | Verdict | Main reason |
|---|---|---|
| **KICKS 1.5.0** | **Feasible, recommended** | CICS-style COBOL that supports our compiler; a public project already runs it on TK5. No rollback |
| **INTERCOMM 9.0** | **Potentially feasible** | Real multi-user transaction monitor, already on disk. Complex, no built sample application, non-commercial licence |
| **Native TSO (MAP3270)** | **Feasible fallback** | Installed and simplest. Locking and recovery must be written by us |

KICKS cannot undo a half-finished transaction. The design in section 9 avoids this: each online transaction writes one
record, and batch posts it later.

## 2. INTERCOMM findings

**Status: installed and configured, but not running or proven here.**
- Version 9.0 on volume `INT001`, with source, load modules and build jobs.
- The start procedure (`SYS2.PROCLIB(ICOMEXEC)`) and VTAM definition (`SYS1.VTAMLST(AICOM)`, listed in `ATCCON01`) are in
  place. VTAM shows `INTERCOM` as INACT, meaning not started.
- A supplied 2022 log (TK5 `Packages/intercomm`) shows a clean start and stop on TK4-. It shows no 3270 user session.
- History: introduced in 1968 by Programming Methods Inc, later owned by Informatics, sold to SDA Products in 1979 [1].
  Later manuals carry Isogon's name; Tetragon Software holds the copyright.

| Topic | Finding |
|---|---|
| Documentation | Good: 10 manuals on disk and more online [2] |
| Examples | COBOL, PL/I and assembler sample source. The installer's to-do list still includes building the workshop applications |
| Start and stop | Batch job `INT.JCL.CNTL(RUNICOM)`; stop by replying `NRCD` on the console |
| 3270 terminals | Supported through VTAM, seven screens defined. The names differ from TK5's (`LU0C0` against `CUU0C0`); whether that matters is not established |
| Screens | Message Mapping Utilities (MMU) provide maps for menus and data entry |
| COBOL | ANS COBOL is supported, and the supplied procedure calls our compiler (`IKFCBL00`) |
| Assembler | Native language of the product; control tables are assembler macros |
| Data and VSAM | BDAM, ISAM and VSAM (KSDS, ESDS, RRDS) |
| Concurrent users | Many users in one region |
| Locking | VSAM locks a control interval during update, with no timeout [3] |
| Integrity and recovery | Documented logging, restart and automatic backout of a failed transaction [4][5]. **Checkpointing is switched off in the supplied setup** (`GENSW=7C` in `INT.SYMUSR(INTSPA)`) |
| Batch integration | Possible, but online files must be closed or released first |
| Automated tests | s3270 should work; a built-in terminal simulator is also documented |
| Maintainability | Weak: table changes require assembly and a relink. The installer calls a full rebuild "a royal pain of a minefield" |

According to the manuals it could run a realistic interactive bank, and it has the strongest design for that. No
banking-type update has been demonstrated on this system.

## 3. KICKS findings

**Status: not installed.** Version 1.5.0 (2014) is the latest found. The official site is online, and another project
reported downloading the package from it in September 2026.
- TK5 evidence: that project runs KICKS on TK5 with s3270, a sign-on screen, a menu and VSAM reads [6]. It used base TK5,
  not Update 6. Its published results stop at the menu and do not show account updates.
- Compiler: supports the MVT ANS COBOL compiler supplied with turnkey MVS, using `K2KCOBCL` [7]. No extra compiler.
- Installation: needs a TSO region of at least 4 MB. The default VSAM volume `PUB002` is not among our online volumes, so
  the install jobs need changing.

| Genuinely CICS-compatible | Similar on the surface only |
|---|---|
| `EXEC CICS` command style, translated before compilation | Each user runs a private copy inside TSO; no shared CICS region |
| BMS maps, `SEND MAP` and `RECEIVE MAP` | `SYNCPOINT ROLLBACK` is accepted but **does nothing** by default |
| `LINK`, `XCTL`, `RETURN TRANSID` | No VSAM backout after an abend |
| VSAM read, update, browse and delete | No journaling; it was planned for a later release |
| `ENQ`/`DEQ`, temporary storage, abend handling | "Sharing" opens and closes files per transaction, one user at a time |

Other limits:
- Tasks that open files in different orders can deadlock; KICKS then abends one.
- Files cannot be shared safely with ordinary batch jobs that are running [8].
- Some commands are missing, such as `INQUIRE PROGRAM`.
- Programs must use COBOL-68 style, without `END-IF` or `EVALUATE`.

Testing is a strength: it works with s3270 and has a batch mode with a simulated terminal.

## 4. Comparative assessment

Native TSO means MAP3270 3.2.x, installed and callable from COBOL [9]. TK5 also includes the FSI and ISPF 2.2 screen tools.

| Criterion | INTERCOMM | KICKS | Native TSO |
|---|---|---|---|
| Fit with our system | Installed, unproven | Good, not installed | Installed |
| Legal availability | Non-commercial only | Free, with conditions | GPL v3 (MAP3270) |
| Historical authenticity | **Highest** | Modern recreation of CICS style | Period technique, modern library |
| Interactive banking | Strong | Good | Basic |
| COBOL integration | Good, many special calls | **Good, CICS style** | Good, simple calls |
| Screen development | MMU maps | **BMS maps** | MAP3270 panels |
| Persistent data | VSAM, BDAM, ISAM | VSAM | VSAM through the ISAM interface |
| Transaction integrity | **Strong when configured** | Weak | None built in |
| Concurrent users | **Best** | Moderate | Do it yourself |
| Recovery | **Best when configured** | Minimal | None |
| Installation effort | Low to start, high to configure | Moderate | Very low |
| Development effort | High | **Moderate** | Low, rising with locking |
| Documentation | Extensive | Good, plus CICS books | Limited |
| Automated testing | Possible | **Best** | Good |
| Demonstration quality | Impressive, harder to explain | **Best** | Modest |
| Modernization relevance | Low to moderate | **High** | Low |
| Maintainability | Low | Moderate; product appears inactive | Moderate |

The ratings are judgements based on the findings above, not measurements.

## 5. Licensing considerations
- INTERCOMM: use "in any form" must be **non-commercial** [10]. Internal company, customer or sales demonstrations could
  fall outside that. Get written permission from Tetragon first.
- KICKS: free use on an organization's secure computers. Redistribution must be free and include the complete original
  package. Do not put individual KICKS files in this repository [11].
- MAP3270: GPL v3 obligations apply if programs that include it are distributed.

This is a reading of the licences, not legal advice.

## 6. Missing prerequisites
- KICKS: approval to download and install, a cold backup, disk space, adjusted install jobs, a confirmed 4 MB TSO region.
- INTERCOMM: licence clarity, a proven 3270 login, a built application, and recovery configured and tested.
- Native TSO: a locking routine, probably in assembler, and a recovery design.

## 7. Technical risks
- KICKS: partial updates after an abend, file contention, no active maintenance found.
- INTERCOMM: a bad table or link change can stop the whole region, and few people know the product.
- All options: online and batch must not update the same file at the same time.

## 8. Remaining uncertainties
- KICKS on TK5 Update 6, and with several users updating at once.
- Whether INTERCOMM's terminal definitions work on TK5, and whether its backout works in this build.
- Whether the lab user has enough access to run or change INTERCOMM.
- ISPF 2.2 licence terms, which were not found.

## 9. Recommended architecture

```
3270 / s3270 -> TSO -> KICKS screens (BMS)
                         |- read:  online copy of the accounts
                         `- write: ONE record to a pending-transactions file
                                         |  online closed
                      existing COBOL batch: validate, post, report, restart
                                         |
                      refreshed online copy of the accounts
```

- Integrity: one record per transfer means no half-completed transfer. A unique transaction ID prevents duplicates.
- Recovery: the existing batch restart remains the recovery mechanism.
- Modernization: screens, business rules and posting stay separate, so each can be replaced later.
- Trade-off: balances are posted by batch. Screens should show "posted balance" and "pending" separately.

## 10. Proposed minimal proof of concept (approved later, D-022)

Scope: one menu, one account inquiry and one transfer request, with synthetic data and separate test datasets.
1. Take a cold backup, then install KICKS in its own datasets.
2. Run a supplied KICKS sample.
3. Build the menu and account inquiry.
4. Add the transfer request, which writes one pending record.
5. Pass the pending records to a test copy of the banking batch.

It passes only if:
- s3270 completes every screen, including invalid input.
- Two users can submit at the same time without losing or duplicating a record.
- An abend before the write leaves no record, and one after it leaves exactly one.
- Batch totals match results worked out by hand.
- The current banking tests still pass.

Stop if KICKS does not install cleanly on Update 6 or the two-user test fails. MAP3270 is then the fallback.

## Evidence and sources

Local evidence (git-ignored): results/jobs/LABPDS-JOB05474 and LABPDS-JOB05477 (library members), LABINT-JOB05489
(INTERCOMM notes, procedures, VTAMLST), LABSHOW-JOB05481 to JOB05495 (licence, tables, macro).

1. [INTERCOMM product profile, 1982](https://intercomm.pocnet.net/INTERCOMM%20Brochure.pdf)
2. [INTERCOMM manual archive](https://intercomm.pocnet.net/)
3. INTERCOMM COBOL Programmers Guide, PDF page 95 (local TK5 `doc` folder)
4. [INTERCOMM Concepts and Facilities](https://intercomm.pocnet.net/INTERCOMM%20Concepts%20and%20Facilities%20Release%209%201987.pdf), PDF pages 127-131
5. [INTERCOMM File Recovery Users Guide](https://intercomm.pocnet.net/INTERCOMM%20File%20Recovery%20Users%20Guide%20Release%209%20-%2010%201989.pdf), PDF pages 66-68
6. [KICKS on TK5 with CardDemo](https://github.com/COG-GTM/cardDemo-env/pull/3)
7. [KICKS programming guide](https://www.kicksfortso.com/User's%20Guide%201.5.0/Programming.shtml)
8. [KICKS user guide, including file sharing](https://github.com/moshix/kicks/tree/master/kicks-tso-v1r5m0/User's%20Guide)
9. MAP3270 Tutorial (local TK5 `doc` folder)
10. `INT.$LICENSE` on our system; [release background](https://www.mail-archive.com/ibm-main@listserv.ua.edu/msg119065.html)
11. [KICKS licence](https://github.com/moshix/kicks/blob/master/license.memo); [Jay Moseley's installation guide](https://www.jaymoseley.com/hercules/kicks/index.htm)
