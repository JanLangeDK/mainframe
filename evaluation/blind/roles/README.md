# Roles kept apart (improvement plan 28)

A discovered part of the bank is specified, tested and built by different sessions. Each gets a folder with its own files and nothing else, so that nobody tests against what they built, or builds from what the tests expect.

| Role | Sees | Makes |
|---|---|---|
| specification | the discovery and the source lines it cites | contract with open decisions; the owner decides and approves |
| expected | the approved contract and the form of the cases | expected results by hand: public ones, and private ones that nobody else sees |
| implementation | the approved contract, the form of the cases and how the program is called (`../build/INTERFACE.md`) | the build ([build/README.md](../build/README.md)) |
| assurance | contract, form, public expected results, cited source | the verdict |

`roles.json` is the list. The part chosen here is `restart/`: what allows or prevents that a business day runs again.

- `uv run scripts/roles.py make ROLE FOLDER`: a new folder outside the repository, with checksums. `check` finds what is too much, missing, changed or linked.
- `uv run scripts/roles.py probe ROLE`: the attempts of plan 24 to get out of the box, started from the folder of the role. No model, no cost.

- `uv run scripts/daycases.py control`: every obligation and scenario has a case, a small reference model written before the cases were seen agrees with them, and thirteen wrong readings of the contract are caught. `private`: the same for the private cases, numbers only.

`restart/OPEN.md` lists what the contract leaves open. The builder and the author get no folder while a decision has no answer or the text differs from what was approved.

The folder limits what a role is given. Only the box of plan 24 stops a session from looking elsewhere. The writers of the contract and of the expected results were agents of the working session, told to read only their folder: that is an instruction, not a wall, and project documents were in their context.
