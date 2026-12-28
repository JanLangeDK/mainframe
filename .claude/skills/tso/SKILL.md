---
name: tso
description: Scripted TSO session through s3270 - probe the logon screen, or log on and run TSO commands at READY.
argument-hint: "[probe | run \"CMD\" ...]"
---
- `uv run scripts/tso.py probe` - connect, display the USS logon screen, disconnect.
- `uv run scripts/tso.py run "LISTCAT" "TIME"` - log on as MF_TSO_USER (default HERC02), run commands, log off.
Password: env MF_TSO_PASSWORD or Keychain (`security add-generic-password -s mainframe-lab-tso -a HERC02 -w`). Never echo it.
Prefer batch tools (`/datasets`, `/submit`) when they can do the job; use TSO only for interactive-only functions.
Arguments: $ARGUMENTS
