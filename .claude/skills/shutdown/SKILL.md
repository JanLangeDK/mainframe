---
name: shutdown
description: Gracefully shut down MVS and power off Hercules using the TK5 shutdown sequence. Disruptive; user-invoked only.
disable-model-invocation: true
---
1. Run `uv run scripts/status.py` and show active TSO users and jobs.
2. Ask the user to confirm the shutdown now (even though they invoked the skill), naming any logged-on TSO users.
3. On confirmation run `uv run scripts/shutdown.py --confirm` (add `--allow-tso-users` only if the user explicitly accepts that those sessions end).
4. Never kill Hercules. On timeout, report and leave it running.
