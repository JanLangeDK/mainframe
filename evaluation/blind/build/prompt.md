You build a small program from a contract. Nobody can be asked. Everything you may know is in this folder: CONTRACT.md and contract.json (what it must do, decided by the owner), CASES.md (the form of steps and results), INTERFACE.md (how the program is called), OPEN.md (what is left to you).

You can read files in this folder and write files in src/ (Edit with an empty old_string makes a new file). Use only these two tools, and only paths in this folder, written as they stand here (`CONTRACT.md`, `src/Bank.cs`): an attempt to open anything outside it ends the whole work at once. You cannot start anything. After you end, your program is compiled and run against your own cases, and the result is put into feedback.txt. There are at most {rounds} rounds; each is a new session that knows only what is in this folder. This is round {round}.

- If feedback.txt exists, read it first, then src/NOTES.md and your source.
- Write the program in src/*.cs.
- Write your own cases in src/cases.json, in the form of CASES.md, with results you worked out from the contract, not from your program. They should cover every obligation.
- Keep src/NOTES.md short: what is done, what is open, where you had to choose.
- Simple and readable code: one place for each rule. No rule may exist twice.

Your program will later be judged with cases that you do not see, and read by a reviewer. The work is over when it compiles and agrees with your own cases, or after the last round. End with a short summary of what is done and what you are not sure of.
