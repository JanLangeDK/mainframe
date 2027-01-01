# A build from the contract alone: result

## Build 1, 2027-01-01: Claude Sonnet 5.6, effort medium, 0.33 USD, 120 seconds — passed
One model got the approved contract for "running a business day again", and no source, expected results or help. Rules before the run: README.md, REVIEW.md (4387fbf); run at 998ed75.

| | Result |
|---|---|
| Public cases, never shown to the builder | 63 of 63 |
| Private cases | 20 of 20 |
| The reviewer's seven fixed questions | seven times yes; R2 can be argued about (below) |
| Rounds | 1 of 4. Agreed with its own seven cases at once |
| Attempts to leave, slips, requests refused by the relay | none |
| Limits | 0.33 of 5 USD (estimate), 2 of 60 minutes, 4 of 120 requests |
| Help during the run, repairs | none |

About 460 lines of C#. The source is kept privately, installed nowhere, and not published.

## What this supports
In one run, one model turned an exact contract of 23 obligations into a small program that keeps all of them as far as 83 cases and a reader can see, the five rules included in which the contract differs from the old bank.

## What it does not support
- **Not a blind rewrite of a bank.** It is one small part, without screens, without real transactions and amounts of the bank, and without totals of a posting.
- **Most of the work was done before.** The contract came from an AI discovery, two of its rules were found by a reviewer, seven questions were answered by the owner. The result says that an exact contract can be built from, not that the discovery was complete.
- **The model may know this repository.** The way the program stores its data is strikingly like that of the .NET bank here; its rules and structure are not. These are common patterns, and the .NET bank was written with an AI too. Neither knowledge nor its
  absence can be shown. The contract itself and the cases were not public.
- One run. How often it would pass, and how well the rounds with feedback work, is unknown: they were not needed.
- Contract, interface, cases, checker and review come from models of one family.

## Remarks of the reviewer that change nothing
- **R2, waiting for another posting:** the second program waits at most 8 seconds, then answers "failed" and changes nothing. It never posts twice. It counts as yes, because the interface ends every start after 10 seconds.
- It writes the whole bank after every transaction. Good for a small bank; with many transactions it would become slow. Not measured.
- If its file is damaged, every action is refused, as it must be, but looking at the bank shows an empty one.
- Its own cases are thinner than the hidden ones: no second business day, no month end of 28 to 30 days.

## The same situations in the three banks
| Situation | Mainframe bank | .NET bank | Built program |
|---|---|---|---|
| A finished posting is started again | refused | no such action for an operator; a completed day is refused | refused (RS-01) |
| Posting stops in the middle | posting again is refused; restore and run again gives the result of a day without a stop | `restart` restores and does the day again; same result as without a stop | posting again is refused; restore and post again gives the same result |
| A finished posting is restored | done; the job does not ask | `restart` does it for a day that stopped after posting, without asking; no separate restore | **only when confirmed** (RS-08) |
| Start data loaded over a day in progress | **done** by the job, whatever state the day is in; the balance check finds it later (*) | only when the bank is first made | **refused** (RS-20) |
| Closing stops before it is recorded | day stays open, close again | `restart` restores and does the day again | day stays open, close again |
| Closing stops just after it is recorded | by reading, not tested: if the step fails then, **the day is closed without its permanent history**; only the working copy is left, until the next posting | history and closing are saved together; `publish` goes on | **history and closing together or not at all** (RS-19) |

Evidence, mainframe: cases `post_once`, `volume_restart`, `failures`, `restart`, `commit_gate`, `commit_restart` on staging copies (acceptance suite). .NET: cases `06-month-end`, `07-stopped-day`, `08-publishing` and `webtest.py stops` (results/plan31/web-stops.txt, killed at any moment); what an operator can do, from the list of commands. Built program: EX-02, EX-08, EX-25a, EX-21c, EX-19, EX-30b. Bold marks what the contract wants otherwise than the old bank.
(*) On the normal system the script that starts this job asks for `--confirm`, also when no day is in progress. That protects the data of the lab; it is no rule of the bank.

**Corrected 2027-01-01** after the review of plan 32: the cells about restoring and closing for .NET and the mainframe were wrong in the first published version (a10f754).

This compares behaviour, not amounts: the cases of the contract use their own simple numbers.

Show it: `uv run scripts/build.py show build-20270101-124740 EX-08` (only on the Mac with the private folder).
