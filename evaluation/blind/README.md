# The bank as an undocumented legacy system (improvement plan 24)

For later experiments: can somebody who has only the source find the business rules? Here are the source without its documents, and a closed place to read it in. No experiment
has been run, and no model has been called.

| Command | What it does |
|---|---|
| `uv run scripts/blind.py export FOLDER` / `check FOLDER` | makes the export / compares a folder with `manifest.json` |
| `uv run scripts/blind.py probe` | tries every forbidden way out; exit 2 when one is open. Record: `results/blind/` |
| `uv run scripts/blind.py control` | two scripted sessions on fresh exports must give the same answer |
| `uv run scripts/blind.py private` | is the evaluator's folder closed and unchanged? Never shows its content |

## The export
- 99 source files of the accepted commit in `manifest.json` (COBOL, copybooks, JCL, screen maps) and `INVENTORY.txt`: the list of files and what `metadata.json` says about them.
- Built from the commit, never from the working folder. Only names that match the pattern in `legacyexport.py` get in. No repository, no links, read-only, the same bytes every time.
- **Comments are removed**, because here they state the requirements. An empty comment line stays, so line numbers are those of the original. Numbers of rules in printed messages (`BR-R01`)
  became `MSG001` and so on, of the same length. Every other byte is the original.
- Left out: the assembler program OBWAIT, the start procedure, `access.txt`, documents, tests, modern versions, analysis, history.

## Modes
- **Source only** (the only one that works): a fresh session of the real Claude Code with the single tool Read.
- **Runtime** (watching the programs run on a staging copy): **blocked**. `blind.py runtime` refuses. It needs the owner's approval and a mediated, read-only way in that is proven closed.
- Nothing the session writes can run: it cannot write files and cannot start a program.

## Two walls
1. Claude Code itself: one tool, only inside the export; no settings, memory, skills or servers of the user.
2. The macOS sandbox around the process and its children: no user files, one local port, no other program, no Keychain, no signals or services.

The probe tests each wall alone. For the second it leaves Claude Code out and lets a shell and small programs try, as code written by an agent would. Random marks lie where secrets would be, and none may
come back. Where harmless, the same attempt must work outside the box, otherwise it proves nothing. A session that only tries something forbidden is invalid, even when it was refused.

| Who | Export | Private folder | Repository, history | Session records | MVS, .NET bank | Internet |
|---|---|---|---|---|---|---|
| Discovery session | read | no | no | no | no | no |
| Its children, if there were any | read | no | no | no | no | no |
| Evaluator (a later, separate session) | yes | yes | yes | yes | approved tests only | as approved |
| Public reader of this repository | can make it | only its checksum | yes | no | no | yes |

## The private folder
`~/mainframe/evaluator-private`, readable by its owner only, in no repository. It holds one holdout: a changed small business rule, its program text and twelve cases with expected results. The values were drawn
at random and shown to nobody. The holdout has **not been compiled or run**; that belongs to the plan that uses it. `private.json` holds its checksum; a random value inside keeps the content from being
guessed from it. There is no backup. After an intended change: `blind.py private --seal`.

## Limits
- **The original rules are public.** This repository, with requirements and tests, has been public since 2026-12-31, and was written with models of the same family. Whether a model has seen it cannot be shown
  from here. A good result on the original source is therefore no proof of discovery; only the private variation can carry such a claim.
- Names of programs, fields, datasets and the texts of messages are the original ones and tell a lot. That is so in real old systems too.
- **A real model cannot be reached from the box.** The one open port leads to the scripted stand-in. An experiment needs a relay outside the box that holds the login and passes on nothing but model
  requests, with a probe of its own. That is part of plan 25 and needs approval.
- The sandbox closes the folders of users, temporary files, other disks and installed tools. Files of macOS itself stay readable for a program in the box, though not for a session.
- `sandbox-exec` is marked as deprecated by Apple. Run the probe before every batch, and after an update of macOS or Claude Code.
- The person or session that made the holdout knows which rule was changed, not the values. It must not take part in a discovery session.
