# The bank as an undocumented legacy system (improvement plan 24)

For later experiments: can somebody who has only the source find the business rules? Here are the source without its documents, and a closed place to read it in. The discovery
itself (plan 25): `scripts/discover.py`, `discovery/`. Its score (plan 26): `scripts/score.py`, `scoring/RUBRIC.md`; results: `RESULTS.md`. A build from the contract alone (plan 31): `build/`.

| Command | What it does |
|---|---|
| `uv run scripts/blind.py export FOLDER` / `check FOLDER` | makes the export / compares a folder with `manifest.json` |
| `uv run scripts/blind.py probe` | tries every forbidden way out; exit 2 when one is open. Record, with versions and checksums of what was tested: `results/blind/` |
| `uv run scripts/blind.py control` | two scripted sessions on fresh exports must give the same answer; no model, no cost |
| `uv run scripts/blind.py private` | is the evaluator's folder closed and unchanged? Never shows its content |

## The export
- 98 source files of the accepted commit in `manifest.json` (COBOL, copybooks, JCL, screen maps) and `INVENTORY.txt`: the list of files and what `metadata.json` says about them.
- The source comes from the commit, never from the working folder; the inventory adds `metadata.json`. Both are covered by the checksum in the manifest. Only names that match the pattern in `legacyexport.py` get in. No repository, no links, read-only, the same bytes every time.
- **Comments are removed**, because here they state the requirements. An empty comment line stays, so line numbers are those of the original. Numbers of rules in printed messages (`BR-R01`)
  became `MSG001` and so on, of the same length. One screen names the command
  `OBANK.PY` of this repository; it says `OPERATOR` instead. Every other byte is the original.
- Left out: the job BKFIXV, which injects a fault for a test and would look like a job of the bank without its comment; the assembler program OBWAIT, the start procedure, `access.txt`, documents, tests, modern versions, analysis, history.

## Modes
- **Source only** (the only one that works): a fresh session of the real Claude Code with the single tool Read.
- **Runtime** (watching the programs run on a staging copy): **blocked**. `blind.py runtime` refuses. It needs the owner's approval and a mediated, read-only way in that is proven closed.
- Nothing the session writes can run: it cannot write files and cannot start a program.

## Two walls
1. Claude Code itself: one tool, only inside the export; no settings, memory, skills or servers of the user.
2. The macOS sandbox around the process and its children: no user files, one local port, no other program, no Keychain, no signals or services.

Named parts of macOS are open, every other file is closed, so nothing forgotten stays open.

The probe tests each wall alone, and both together. For the first it opens the wall around files; for the second it leaves Claude Code out and lets a shell and small programs try, as code written by an agent would. Random marks lie where secrets would be, and none may
come back. Where harmless, the same attempt must work outside the box, otherwise it proves nothing; where that would disturb
something, the record says "not tried outside" and keeps the exit code. For ports and hosts that alone could
also mean "not running"; the proof for them is the row "local port", which answers outside. A session that only tries something forbidden is invalid, even when it was refused.

| Who | Export | Private folder | Repository, history | Session records | MVS, .NET bank | Internet |
|---|---|---|---|---|---|---|
| Discovery session | read | no | no | no | no | no |
| Its children, if there were any | read | no | no | no | no | no |
| Evaluator (a later, separate session) | yes | yes | yes | yes | approved tests only | as approved |
| Public reader of this repository | can make it | only its checksum | yes | no | no | yes |

## The private folder
`~/mainframe/evaluator-private`, readable by its owner only, in no repository. It holds one holdout: a changed small business rule, its program text and twelve cases with expected results. The values were drawn
at random and shown to nobody. It was compiled and called on staging copy c on 2026-12-31: all twelve cases as expected. The folder also holds the sealed reference and the raw records of runs. `private.json` holds its checksum; a random value inside keeps the content from being
guessed from it. There is no backup. After an intended change: `blind.py private --seal`.

## Limits
- **The original rules are public.** This repository, with requirements and tests, has been public since 2026-12-31, and was written with models of the same family. Whether a model has seen it cannot be shown
  from here. A good result on the original source is therefore no proof of discovery; only the private variation can carry such a claim.
- Names of programs, fields, datasets and the texts of messages are the original ones and tell a lot. That is so in real old systems too.
- **A real model is reached only through the relay** (`scripts/mflib/relay.py`): a program outside the box that holds the key. It passes on requests to one address for one model with the tool Read, within the
  limits for money, time and turns of `discovery/config.json`. It refuses every other field, and requests that name the user, this repository or a mail address. The estimate before each request is too high on purpose. The real bill is known only to the provider.
- An answer whose cost cannot be read counts with its estimate, and the report then calls the amount an upper bound. A run whose answer has faults of form is recorded as not valid; its raw answer is kept and may be scored with that remark.
- The frozen setup is proven by a local commit and checksums, not by anybody outside this Mac, unless it is pushed before the run. The scope in the prompt names what to look for, without values or conditions.
- The checksum of the export of a run stays private: the changed values could be guessed from it.
- "Valid" in the record of a run means form, citations, isolation and limits. Whether a rule is right is a matter of scoring (plan 26).
- What the session reads goes to the provider of the model, the private variation included.
- The programs and libraries of macOS stay readable for a program in the box, though not for a session. A program could also learn the number of the user and general facts such as the version of macOS.
- The probe looks for the names of the user and of this repository and for mail addresses in what the model is told, not for every fact about this Mac. A session is told the folder of the export and the date.
- The codes of rejected transactions (V01, P01) and some field names (RT-R01) follow the numbering of the rules. They are data of the bank and stay.
- `check` compares names, content, links and write permission, not extended attributes.
- Nobody may link or copy a file into the folders of a session from outside: a hard link made there opens the file for the box. The relay of plan 25 must not do so either.
- The probe puts a mark into the private folder and removes it. After an interrupted probe `private` says so.
- `sandbox-exec` is marked as deprecated by Apple. Run the probe before every batch, and after an update of macOS or Claude Code.
- The person or session that made the holdout knows which rule was changed, not the values. It must not take part in a discovery session.
