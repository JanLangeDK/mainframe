# Mainframe Lab: a COBOL bank on MVS 3.8j, built and tested by AI agents

A small bank runs on an IBM mainframe operating system from the 1970s-80s, on a Mac. AI agents (Claude Code) wrote the COBOL, the JCL and the modern versions;
scripts run everything for real and check the results; an independent AI reviewer tries to prove them wrong; a person decides what may be changed.

| The bank on the mainframe (COBOL, 3270 screen) | The same bank in .NET 10 (browser) |
|---|---|
| ![Account inquiry on a 3270 screen](docs/online/screens/2-account-inquiry.png) | ![The same account in the browser](docs/online/screens/net-4-account-waiting.png) |

Both are tested against the same expected answers: 11 workflow cases, 194 steps ([comparison](docs/online/COMPARISON.md)).

> A laboratory with synthetic data only. Not a real bank, no real sign-in, not ready for production.

## Try it without a mainframe
You need [uv](https://docs.astral.sh/uv/) and the [.NET 10 SDK](https://dotnet.microsoft.com/download). Tested on macOS (Apple Silicon) only.

**The bank in the browser**
```sh
git clone https://github.com/JanLangeDK/mainframe.git && cd mainframe
dotnet build modernization/online/Online.slnx -c Release --artifacts-path modernization/online/artifacts
dotnet modernization/online/artifacts/bin/Web/release/Bank.Web.dll
```
Open http://localhost:5080 and choose a user; there is no password. A guided tour, with a business day: [DEMO.md](modernization/online/DEMO.md).

**The tests**
```sh
uv run scripts/banktest.py --impl python-semantic   # the nightly batch in Python, against results from the mainframe
uv run scripts/equivalence.py --impl web            # the 194 steps through the browser pages
uv run scripts/offline.py                           # unit tests, analysis, recorded results, secrets
```

## What is in here
| Part | Where |
|---|---|
| **Banking batch**: validation, posting, interest, statements, reconciliation, restart. COBOL-68 and JCL | [banking/](banking), [docs/banking/](docs/banking) |
| **Online bank on 3270 screens**: inquiry, deposits, withdrawals, transfers, history, roles. COBOL under KICKS | [banking/online/](banking/online), [docs/online/DEMO.md](docs/online/DEMO.md) |
| **Six modern versions of the batch**: Python (three designs), C#, Java, Rust, checked against the mainframe's output | [modernization/banking/](modernization/banking) |
| **Online bank in .NET 10**: browser pages and an operator's command | [modernization/online/](modernization/online) |
| **Legacy analysis**: rules, call graph and risks generated from the COBOL and JCL | [analysis/banking/](analysis/banking) |
| **AI evaluation**: twelve tasks that compare one agent with a team of agents | [evaluation/](evaluation), [results](evaluation/RESULTS.md) |
| **Blind experiment**: what an AI finds and builds when only the COBOL is left | [report](docs/BLIND-MODERNIZATION.md), [evaluation/blind/](evaluation/blind) |
| **The factory**: scripts that submit jobs, drive screens and read the evidence; agents, skills and rules for Claude Code | [scripts/](scripts), [.claude/](.claude), [CLAUDE.md](CLAUDE.md) |
| **Payroll**: the first program, on MVS and in Python | [cobol/](cobol), [modernization/payroll/](modernization/payroll) |

## How it works
- **Evidence, not promises.** A job counts as successful only when the return codes printed by MVS say so.
- **Expected results come from the specification**, worked out by hand, never copied from a program's output.
- **The reviewer is separate.** The `qa` agent cannot change files. Its reviews, also the failed ones, are in [docs/qa/](docs/qa).
- **People decide** about restarts, configuration, cost and business rules. The reasons are in [docs/DECISIONS.md](docs/DECISIONS.md); what went wrong is in [docs/JOURNAL.md](docs/JOURNAL.md).

## Run it with the mainframe
Not a one-click setup: the scripts expect the author's layout, a Mac with Apple Silicon and these parts, which are not included.
- [MVS 3.8j TK5](https://www.prince-webdesign.nl/tk5) in `~/mainframe/tk5/mvs-tk5`, and Hercules 4.9.1, `tmux` and `s3270` from Homebrew.
- [KICKS](https://www.kicksfortso.com/) for the online screens: [installation](docs/online/INSTALL.md).
- The TSO password of HERC02 in the macOS Keychain. Change the public default passwords of TK5 first: [RUNBOOK](docs/RUNBOOK.md).
- For all modern versions also Rust (`cargo`) and Homebrew `openjdk`.

Then:
```sh
uv run scripts/status.py             # is MVS up, and reachable from this computer only?
uv run scripts/banktest.py posting   # one banking case on MVS
```
Starting, stopping, backup and test copies: [RUNBOOK](docs/RUNBOOK.md). A presentation of 15 minutes: [PRESENTER](docs/online/PRESENTER.md).

## Read more
[Architecture](docs/ARCHITECTURE.md) · [current state](docs/HANDOFF.md) · [plan](docs/PLAN.md) · [COBOL-68 rules found by testing](.claude/rules/cobol-68.md) · [releases and their evidence](docs/releases/README.md).
Raw evidence (`results/`) stays on the author's Mac. Commit ids in older documents: [COMMIT-IDS](docs/COMMIT-IDS.md).

## License
MIT, see [LICENSE](LICENSE). It covers the files of this repository only. MVS 3.8j (TK5), Hercules and KICKS are not included and have their own terms.
