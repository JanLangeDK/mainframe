# How the program is called

The contract says what the program must do, CASES.md how steps and results are written. This page says only how the two meet.

- C# for .NET 10, source files `src/*.cs`, nothing but the base library. They are compiled together into one console program (implicit usings and nullable are on). No project file is needed or used.
- **The program is started anew for every step.** It gets one argument, an existing folder, reads one JSON object from standard input, writes one JSON object to standard output and ends with exit code 0.
  Source generators do not run.
  Everything that must last has to be in files in that folder. It can write nowhere else, has no network and can start no other program. A start may take at most 10 seconds.
- Two starts can work at the same time on the same folder.

| Input | Output |
|---|---|
| `{"do": "start", "accounts": {...}, "customers": [...], "last_closed": "..."}`: the bank a case starts with; always the first call on an empty folder | `{}` |
| `{"do": "see"}`: changes nothing | every field of "What can be expected" except `result`, always all of them, in the form of CASES.md. Empty: `""`, `[]`, `{}` |
| a step of CASES.md with its fields, without `expect` | `{"result": "accepted"}`, `{"result": "refused", "reason": "..."}` or `{"result": "failed", "reason": "..."}`. The reason is a sentence for the person who asked, never empty |
| `add`, `damage` | `{}` |

- `post twice` is never an input: two programs are started at the same time, both with `{"do": "post", ...}`. A fault is given to both; it strikes the one that works first, and the other must not reach it.
- A fault means that the work stops at that point, as if the program had been ended there; then the program answers `failed`. What must be seen afterwards is what the contract says, also after a fault.
- Totals of a posting, which the contract mentions, are not asked for in this build: there is no place here to show them.
- Money is text with two decimals, in input and output.
