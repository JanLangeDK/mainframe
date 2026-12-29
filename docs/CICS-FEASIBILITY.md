# IBM CICS on MVS 3.8j TK5: feasibility (2026-12-29)

**Recommendation: not feasible at present.** The blocker is legal access to the software. On paper, CICS/OS/VS 1.5 fits
MVS 3.8, but no legal source and no documented hobby installation was found. Discovery only: nothing was installed or
changed, and no installation media was downloaded.

## 1. Current status: absent (verified)
- Datasets: the catalog (163 entries) and the VTOCs of all 15 online disks (about 800 entries) contain no CICS name.
- Library members: about 30,000 members in 609 of 612 libraries listed. None starts with `DFH`, the prefix of IBM's CICS
  modules.
- Only matches: `CICSEND` and `CICSCOMP` in `EXH.ESPSRC`. `CICSEND` is a third-party utility that sends commands to CICS
  regions; `CICSCOMP` is in the same source library and was not opened.
- Not listed: `SYS1.SECURE.CNTL` (protected, S913), `SYS1.UADS` and one temporary dataset.
- TK5 files and documentation: no CICS package or manual.
- TK5 includes INTERCOMM (volume INT001), a former CICS competitor licensed for non-commercial use (`INT.$LICENSE`). It
  is not CICS or a CICS component.

Evidence (local, read-only jobs): results/jobs/LABCAT-JOB05471, LABVTOC-JOB05473, LABPDS-JOB05474, LABPDS-JOB05477. The
two LABPDS jobs ended S913 at a protected dataset; the listings before that point were used.

## 2. Compatible versions

| Version | Fit with MVS 3.8j | Basis |
|---|---|---|
| **1.5 (1980)** | **Best documented match** | Runs under OS/VS2 (MVS) [1]; the system guide has an option for "OS/VS2 Release 3.8" [2] |
| 1.4 and earlier | Plausible | Exact requirements not confirmed |
| 1.6 / 1.6.1 | Uncertain | IBM's 1984 catalogue says only "OS/VS, MVS" [3] |
| 1.7 | No | Requires DFP/370 or DFP/XA [4], not found here |
| Later | Not realistic | Assumption: they need newer operating systems |

## 3. Media and licensing
- CICS/OS/VS (5740-XX1) is a licensed product, not part of free MVS. In January 1984 the basic licence cost 1,670 USD a
  month [3].
- No legal download or purchase link was found. The public archives found hold manuals only [5].
- One old lead: a search summary of a forum thread suggested CICS 1.5 might be in CBT file 401. Search results list that
  file as the SPITBOL compiler. The thread itself was unavailable.
- The Hercules FAQ calls the status of MVS 3.8 "somewhat murky" and says licensed IBM products are generally tied to
  specific machines [6]. Free access to MVS gives no right to CICS. An unofficial copy is no legal basis for use.

## 4. Comparable installations
No documented case of IBM CICS on hobby MVS 3.8j, TK4- or TK5 was found. The guides found cover KICKS, a separate
CICS-like product by Mike Noel [7]; they do not show that IBM CICS works.

## 5. Compatibility of CICS 1.5 with this system

| Area | Assessment |
|---|---|
| COBOL, command level (`EXEC CICS`) | **Not supported with our compiler.** We have ANS COBOL V2; IBM lists only Full COBOL V4 and OS/VS COBOL for OS systems [8] |
| COBOL, macro level | Possible. IBM lists ANS COBOL V2, but under another program number than our compiler prints (CB545) [1] |
| Assembler | Likely. The system assembler is installed and CICS supports both programming styles in it |
| VTAM | Likely gap. 1.5 supports ACF/VTAM, a separate product; ours appears to be the older VTAM supplied with MVS |
| 3270 terminals | Possible through BTAM or TCAM, which 1.5 supports. BTAM modules are present and TCAM is running |
| VSAM | Likely. It works here, but not tested with CICS |
| BMS screens | Included in 1.5 |
| Transactions and recovery | 1.5 includes journaling, transaction backout and emergency restart |

## 6. Missing prerequisites
1. A valid IBM licence and the CICS 1.5 installation tape.
2. For command-level COBOL: Full ANS COBOL V4 or OS/VS COBOL, also licensed products.
3. For VTAM terminals: ACF/VTAM. BTAM or TCAM would avoid this.
4. Up to 75 MB of disk space, a tape drive (Hercules can emulate one) and a compatible SMP level.
5. Possibly one or two CICS SVCs in MVS, depending on the options chosen. That needs an IPL and approval.

## 7. Complexity and risks
- Installation: high complexity. Generate CICS from assembler source or load IBM's starter system, then define
  terminals, files, programs and recovery logs. No reliable effort estimate without the tape and program directory.
- Technical risks: missing maintenance, unproven terminal setup, possible conflicts with TK5's own modifications.
- Licensing risk: decisive.

## 8. Remaining uncertainties
- Whether IBM would license CICS 1.5 today. Only IBM can answer that.
- Whether private or members-only groups know of a working installation; those could not be read.
- The exact requirements of 1.6 and of 1.4 or earlier.
- Whether our compiler and VTAM would work in practice despite the documentation.

If IBM confirms in writing that it can license and supply CICS/OS/VS 1.5, the rating becomes **potentially feasible**,
starting with macro-level programs and BTAM or TCAM terminals.

## Sources
1. [CICS/VS 1.5 General Information, 1980](https://bitsavers.org/pdf/ibm/370/CICS_VS/GC33-0066-5_CICS_VS_Version_1_Release_5_General_Information_198005.pdf), PDF pages 12, 62-65, 93
2. [CICS/VS 1.5 System Programmer's Reference](https://bitsavers.org/pdf/ibm/370/CICS_VS/SC33-0069-3_CICS_VS_Version_1_Release_5_System_Programmers_Reference_Manual_May1980.pdf), PDF page 43
3. [IBM software prices and terms, January 1984](https://bitsavers.trailing-edge.com/pdf/ibm/serviceForConsultants/Service_For_Consultants_198401/198401_04_Software_Prices.pdf), PDF pages 39, 92
4. [CICS/VS 1.6 and 1.7 General Information, 1985](https://bitsavers.org/pdf/ibm/370/CICS_VS/GC33-0155-2_CICS_VS_Version_1.6_and_1.7_General_Information_Jul85.pdf), PDF page 58
5. [Bitsavers CICS/VS manuals](https://bitsavers.org/pdf/ibm/370/CICS_VS/)
6. [Hercules FAQ](https://sdl-hercules-390.github.io/html/hercfaq.html)
7. [KICKS installation guide](https://www.jaymoseley.com/hercules/kicks/index.htm)
8. [CICS/VS 1.5 Command Level Reference](https://bitsavers.org/pdf/ibm/370/CICS_VS/SC33-0077-3_CICS_VS_Version_1_Release_5_Application_Programmers_Reference_Command_Level_Jul1981.pdf), PDF pages 35-36
