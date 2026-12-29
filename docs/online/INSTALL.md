# KICKS 1.5.0 installation on TK5 Update 6 (2026-12-29)

## Package
| Item | Value |
|---|---|
| Source | https://www.kicksfortso.com/kicks-tso-v1r5m0.zip (the author's site, Mike Noel) |
| zip SHA-256 | `e0df01bee1988c1c73dbb0a49e082e8ae9fda5822a02f8b9c798583565c177f1` |
| XMI SHA-256 | `5e77e0e5e854b18d9c23c0b4354b20d476fa51995ccf7bb7ba42a8c77709ff96` (checked by `kicks.py verify`) |
| Licence SHA-256 | `b95203e61d8d3fdac718b304c82193a7232689b7c40ae73a6d38d9eb27fa22f1` |
| Kept in | `~/mainframe/thirdparty/kicks-1.5.0/` (outside Git; override with `MF_KICKS`) |

The checksums were recorded at download; the author publishes none to compare with. Licence: free use on the
organization's secure computers; object code must not be modified; redistribution only free of charge and as the complete
original package; no warranty. No KICKS file is in this repository.

## Steps (all as HERC02, no system dataset changed, no operator command, no IPL)
1. `uv run scripts/kicks.py verify`
2. `uv run scripts/kicks.py receive` : XMI through the loopback EBCDIC reader (3506), RECV370 into one library,
   `HERC02.KICKS.V1R5M0.BIGPDS`. Then unpack its 26 members into 26 libraries on TSO002 with the shipped job
   (expected RC 0 for all 26 steps):
   ```sh
   uv run scripts/kicks.py job 'KICKS.V1R5M0.BIGPDS(V1R5M0)' --set 'UID=HERC01=>UID=HERC02' \
     --set 'SPACE=(TRK,(&TRK=>VOL=SER=TSO002,SPACE=(TRK,(&TRK'
   ```
3. `uv run scripts/kicks.py customise` : 575 text replacements (user id, dataset names). RC 4 = some libraries had nothing
   to change. `--dry-run` afterwards must find 0.
4. Sample and internal VSAM files, each expected RC 0:
   ```sh
   for m in 'KICKS.V1R5M0.INSTLIB(LOADMUR)' 'KICKS.V1R5M0.INSTLIB(LOADTAC)' 'KICKS.V1R5M0.INSTLIB(LOADSDB)' \
            'KICKSSYS.V1R5M0.INSTLIB(LODINTRA)' 'KICKSSYS.V1R5M0.INSTLIB(LODTEMP)'; do
     uv run scripts/kicks.py job "$m" --set 'PUB002=>TSO001'; done
   ```
5. Optional, guide step 8: delete `HERC02.KICKS.V1R5M0.BIGPDS` (done here, job KIKDEL).
6. Pilot: `uv run scripts/obank.py setup`, `build`, `reset`.
7. Check: `uv run scripts/onlinetest.py main`.

Volumes: libraries on TSO002, VSAM files on TSO001. Datasets: `HERC02.KICKSSYS.V1R5M0.*`, `HERC02.KICKS.*`,
`HERC02.OBANK.*`.

## Differences from the KICKS guide
- XMI sent as in-stream data of one EBCDIC deck instead of `devinit` of device 10C (no operator command).
- The KFIX clist replaced by a batch job running the same PDSUPDTE edits (KFIX needs a larger DYNAMNBR at logon).
- VSAM volume TSO001 instead of PUB002 (does not exist here).
- Logon procedure not changed: ISPLOGON already has DYNAMNBR=64, and KICKS runs in the default logon region.

## Facts found (verified here)
- KICKS gives ENDFILE, not NOTFND as CICS does, to `STARTBR GTEQ` after the last key.
- Clear on an already blank screen: "Invalid attention ignored"; that text is then read as the transaction id.
- If anything writes lines to the terminal before the first map, the first key is lost. The shipped clist does so: its
  startup messages, and `PARM FIELD TRUNCATED TO 100 CHARACTERS` when many parameters are given. The pilot therefore has
  its own start table (KIKSITOB) and `QUIET(A)`.
- The greeting KSGM redraws itself every few seconds and can swallow the Clear key.
- KEDF + PF18 abends a task before or after a chosen command (abend code KEDF): used for the recovery tests.
- In EBCDIC letters sort before digits: request ids `ON...` come before the control record `000000000000`.
- A dropped terminal line leaves the session running; `HERC02 RECONNECT` at `Logon ===>` continues it.

## Second user
HERC01 can run the pilot too (`EXEC 'HERC02.OBANK.CLIST(OBANK)'`); the tests read its password from the Keychain.

## Removal
Restore the backup taken before the installation (RUNBOOK, needs approval), or delete the three dataset groups above.
