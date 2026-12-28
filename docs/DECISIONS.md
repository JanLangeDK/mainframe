# Decisions

- **D-001 Batch over screens.** Submit JCL through the 3505 ASCII socket reader and read PRINTER1's file; s3270 only for
  TSO-only work. Verified end-to-end; deterministic and fast (20k-record job ≈ 3 s).
- **D-002 Output correlation by JES2 separator pages** (`****A START/END JOB n NAME`) from a byte offset recorded under a lock.
  Hardcopy log not needed. Limitation: jobs from other sources with the same name in the same window could collide (names are prefixed).
- **D-003 No permanent MVS datasets.** Copybooks go into a temporary `&&COPYLIB` per job; source and data are instream.
  Nothing on DASD changes; no approval needed for compiles.
- **D-004 Success = parsed evidence.** RC alone is insufficient (IKF999I with RC=0 observed). Parser checks RCs, abends,
  JCL errors, skipped steps and IKF9xx.
- **D-005 Modern implementation in Python Decimal**, ROUND_HALF_UP to mirror COBOL ROUNDED; equivalence proven by byte
  comparison against expected results and actual MVS output.
- **D-006 (proposed, needs approval) Restrict listeners to loopback.** Options: (a) `CNSLPORT 127.0.0.1:3270` and
  reader `127.0.0.1:3505` via `local_conf/tk5.parm`-style variables (`CNSLPORT`, `RDRPORT` are already `${...}` symbols in
  tk5.cnf) — no file edits in the distribution; (b) HTTP `AUTH` user/password (Hercules has no bind address for HTTP in the
  4.00 docs); (c) enable macOS application firewall to block inbound for hercules (covers all 35 listeners incl. MVS TCP/IP).
  Recommended: (c) + (a). Unverified until tested after restart.
- **D-007 IPL via tmux running the existing `mvs_arm64`** rather than unverified daemon mode (`-d`), keeping the panel attachable.
- **D-008 QA isolation.** QA agent has no Edit/Write and a PreToolUse Bash allowlist hook (`.claude/hooks/qa_bash_guard.py`).
  Frontmatter hooks run only after the workspace trust dialog is accepted.
