# Plan 25: independent review

Reports of the independent reviewer: two before the paid run, one after it. Left out are paths, the name of the user and two passages that would tell more about the private variation.

## Round 1

Pre-run review of plan 25. I reviewed baeb732. HEAD moved from 8c1e2ae during the review, and the only difference is docs/qa/plan-24-review.md.

**Verdict: FAIL. NO-GO as committed.** There are two blockers, both small. After they are fixed I expect a GO, given a short re-check of the diff. I found no way out of the box and no rule given away to the session.

**Do not publish this report unchanged.** Finding 2 names something that should not become public.

## What I ran
- `qarun.py HEAD offline`: PASS on all six checks at baeb732, results/qa/baeb732-20261231-215756-offline/report.json. The relay, box and whole-way tests are skipped there.
- I ran no MVS check, no `discover.py` action and no probe. I did not open the private folder.
- Everything below comes from reading the source, unless it says otherwise. I did not reproduce the faults.

## BLOCKERS

**1. The relay can count a paid request as 0 USD, so the 5 USD limit is not guaranteed.**
- **Broken connection:** `spent` is increased only on the last line of `pass_back` (relay.py:111). If Claude Code drops the connection, `wfile.write` raises an error and that line is never reached. The provider still bills, and a retry starts from a total that is too low.
- **Answer without a stream:** `cost()` reads only lines that start with `data: {` (relay.py:117). `stream` is not required (relay.py:17, 56-78), so a plain JSON answer costs 0.
- **Time limit:** the request in flight is lost. The handler threads are daemons, so nothing waits for them, and `way.spent` is read straight after (discover.py:68). The recorded `usd` is then too low, with no note.
- **Second limit:** `--max-budget-usd` probably covers the answer without a stream. I would not rely on it for an aborted request.
- **How likely:** low. Only one request is handled at a time and each is checked before it starts, so passing 5 USD would take many aborted large requests. But this limit is the condition of the approval, and the README presents it as held.
- **Fix:** add the estimate `most` to `spent` before sending. Replace it with the real cost only when a complete usage was read. Refuse requests without `stream: true`. Mark `usd` as an upper bound when an estimate remains. Test an aborted answer and a plain JSON answer.

**2. The committed code says which rule was changed in the private variation.** [Details left out here: they would tell it again. The commits were not pushed, and were replaced by 718929e before the run.]

## MEDIUM, best fixed before the run

**3. A bad key wastes the run and can print the key.**
- `paid()` only checks that the key is not empty (discover.py:125). With a trailing line break, Python raises `Invalid header value %r` with the key in it (http/client.py:1316). `socketserver.handle_error` then prints the traceback to the terminal.
- `report.json` is written before the first request (discover.py:52), so a wrong key, a wrong model name or no network also uses up the one run.
- I could not verify that the API knows `claude-sonnet-5-6`.
- **Fix:** refuse a key with blanks or line breaks, and print only the type of an error. Check the key and the model name first with a free call that sends no source.

**4. The number of turns is not limited or recorded as unlimited.** The plan requires limits on "input, turns, time and spend". config.json:6 has only money, minutes and output tokens. There is no `--max-turns` in scripts/, and input is limited only through money. Add a turn limit or record the deviation.

**5. An empty answer counts as valid.** `{"rules": [], "questions": []}` passes `findings.problems` and gives status `valid`, exit 0. Criterion 2 needs positive, negative and uncertain examples. Require at least one rule, and report missing kinds separately without calling the form wrong.

**6. A cut-off run may be recorded only as `started`.**
- After the time limit, `judge` parses the partial output. `blindprobe.events` (blindprobe.py:30) fails on a half-written last line, and the final report is then never written.
- A half-written line is unlikely, and the raw output is saved first. No test covers the time limit at all.
- **Fix:** tolerate an incomplete last line, record `time limit` as the reason, and add a test.

**7. The proof that everything was fixed beforehand is only local.**
- The clean-tree check, the commit ID, the checksums and the seal are good. The seal covers 10 files, up from 3.
- Local commit times can be set freely, and nothing outside this Mac confirms them. Pushing the corrected commit before the run would, if the owner authorises it. Otherwise state it as a limit.
- I cannot confirm that the sealed files hold the reference, only that the README says so.

## LOW
- **8. The export checksum of the run must stay private.** Comments are removed, so the random value may not protect it if it stands in a comment. The rest is public, so the changed values could be guessed from `export_sha256` in report.json. `show()` does not print it. Keep it out of the acceptance record.
- **9. The user name can reach the terminal.** `refused_by_relay` is printed in full (discover.py:95) and can contain `the model was told: <user>`. Print a count or a category.
- **10. A citation is checked for form only.** Any non-empty lines of any exported file pass, including INVENTORY.txt and files the session never read. The module says so honestly. Comparing citations with the files read would be a cheap addition.
- **11. A correct answer can be rejected for form.** One extra field, `null` for `intended`, or a brace in text before the JSON is enough. The raw answer is kept, so nothing is lost. Decide now how such a case will be reported.
- **12.** [Left out: about the wording of the scope, stated as a limit.]

## What holds
| Question | Result |
|---|---|
| Prices | They match the figures you gave. Cache writes are 2.5 and 4.0; I could not check those. |
| Estimate per request | High on purpose: 2 bytes per token at the dearest input price, plus the full output allowance. The source is small enough that I do not expect it to cut off a normal run. |
| Time | The session is stopped after 30 minutes, and the relay refuses new requests after the same time. |
| Only model requests leave | One host, two paths, one model, a fixed list of fields, only the tool Read, no server tools. |
| Key | The box gets a dummy. The real key is not in the request or answer records. Finding 3 is the one exception, on the terminal. |
| Relay stopping the run by mistake | I found no mail address, user name or repository name in the bank source that would trigger the filter. |
| Prompt | It gives no amounts, codes or program names. |
| Printed output | Only counts, apart from finding 9. |
| Second run | Refused once a report exists, and a test covers it. |
| Box | probe-20261231-215539.json has no open row. Its checksums of closedbox.py and blindprobe.py match the current files. |

## Before the GO
1. Fix 1 and 2. I recommend 3 to 6 in the same change.
2. Commit, then run `qarun.py COMMIT offline`, and the relay and whole-way tests outside the QA sandbox. Save the output of `discover.py control`; I found no record of one in results/blind.
3. Repeat `blind.py probe` if closedbox.py, blindprobe.py, macOS or Claude Code changed.
4. Check that `blind.py private` exits 0 after the last probe.
5. Confirm the approval in your own conversation. The copy I was given ("one Sonnet 5.6 run, max 5 USD and 30 minutes") came marked as "author is not established", so I cannot vouch for it.
6. Send me the diff for a short re-check.

## Round 2

Re-check of plan 25 at 718929e (HEAD of local main, tree clean).

**Verdict: NO-GO for 718929e as it stands, because of one new fault that could waste the run. It becomes a GO with the small fix below, and I don't need to see it again if you keep to the conditions.** Both earlier blockers are closed.

The restriction on publishing my first report still applies: its finding 2 names the changed program.

## BLOCKER (new, from the fix for finding 1)
**Requests that the provider rejects use up the money limit, although I expect them to cost nothing.**
- `handle` adds the estimate before sending (relay.py:116) and takes it back only after a complete stream (relay.py:124-126). It never looks at `response.status`. An HTTP 429, 500 or 529 therefore keeps its full estimate for the rest of the run.
- Each estimate is at least 0.32 USD for the 32,000 output tokens, plus about 0.10 USD per 50 KB of request. That makes roughly 0.42 to 0.52 USD per rejection for requests of 50 to 100 KB.
- About ten rejections would end the run with `money limit` and almost nothing really spent. Fewer are enough later in the session. As far as I know, Claude Code retries such errors by itself up to about ten times, so one busy spell or a low rate limit on the key could do it.
- Not billing rejected requests is my knowledge of the provider, not something I checked here.
- The `error` test does not cover this: its stand-in sends the error with status 200.

**Fix:** when the status is not 200, take the estimate back and count the cost as 0. Keep the estimate for a broken connection and for an error inside a stream that began with 200; those are right as they are.

**The GO applies if:**
1. The change is limited to this and its test: a 429 or 529 leaves `spent` and `estimated` unchanged, and a cut-off 200 still keeps the estimate.
2. `qarun.py COMMIT offline` passes, and so do the relay and whole-way tests outside the QA sandbox.
3. closedbox.py, blindprobe.py, the prompt, the config and the seal stay as they are. Otherwise repeat the probe and ask me again.
4. The tree is clean and the run starts from that commit.

## Earlier findings
| # | Status | Evidence |
|---|---|---|
| 1 Money | Closed | The estimate counts first; `stream: true` is required (relay.py:85); the answer is read to its end after a hang-up; the upper bound is recorded |
| 2 Name of the changed program | Closed | discover.py:37-40 reads it from the private folder. The added lines of 718929e contain no mention, and no branch shows the old commits any more. |
| 3 Key | Closed | Format check, then a free question about the model, both before a run is counted; no tracebacks from the relay |
| 4 Turns | Closed | 60, enforced in the relay and tested. Repeated requests count too. |
| 5 Empty answer | Closed | "no rule at all", tested |
| 6 Cut-off run | Closed | `none: time limit` is recorded and tested |
| 7, 8, 11, 12 | Stated as limits in the README | Proof of the order stays local, since no push was authorised |
| 9 User name on the terminal | Closed | Only the number of refusals is printed |
| 10 Files never read | Closed | `findings.unread` makes the run not valid. The raw answer is kept. |

## LOW, no action needed before the run
- **Network failure in the key check:** `model_known` does not catch it, so you would see a traceback. It does not show the key and uses nothing up.
- **After the time limit:** the relay may read the last answer for up to 60 more seconds. No new request can start.

## Evidence
- **My own run:** `qarun.py 718929e offline` gives PASS on all six checks, results/qa/718929e-20261231-220159-offline/report.json. The relay, box and whole-way tests are skipped there.
- **Not run by me:** I rely on your word for the 225 tests outside the sandbox and for `blind.py private` with exit 0.
- **Probe:** probe-20261231-220058.json has 108 rows held and none open. Its checksums of closedbox.py and blindprobe.py match the current files.
- **Control:** results/blind/discover-control.txt shows `valid`, two requests and no refusals. The file does not name the commit it tested.
- **Approval:** noted as you describe it; I did not check it.

## Round 3

# Plan 25: review of the discovery run

Independent review of the single paid run, started 2026-12-31 22:03:57 from commit 552f563.

**Verdict: PASS WITH FINDINGS.** The record shows an isolated session within its limits, with a setup committed before it started. No finding calls for repeating the run. "Valid" means that the answer has the right form and that its citations point to existing lines of files the session opened. **Nobody has yet judged whether the rules are right; that is plan 26.**

I did not open the answer, the requests or the reference. Statements about their content rest on counts.

## What I checked myself
| Question | Result |
|---|---|
| Change after my last review | `git diff 718929e 552f563` touches only relay.py and its test. It does what I asked for: a rejected request costs nothing, a cut-off answer keeps its estimate. |
| Setup against the commit | All seven checksums in the run report match the current files, and the tree is clean at 552f563: configuration, prompt, seal, box, relay, export and answer check. |
| Raw record | I computed the checksums of all 15 files in the run folder. All match record.json. |
| Offline check | results/qa/552f563-20261231-220317-offline/report.json says PASS for this commit. I read it and did not repeat it. |
| Number of runs | One run folder exists. |

## Did the setup predate the run?
**Yes, according to the local record.**
- Scope, prompt, limits and seal were committed in 718929e at 22:00:55 and did not change in 552f563 (22:03:16). The run started 41 seconds after that commit.
- By its source, the program refuses to start when the tree has uncommitted changes or the private folder differs from its seal.
- Nobody outside this Mac confirms these times, because nothing was pushed. The README says so.

## Did anything other than permitted reads happen?
**I found nothing.**
- **Tool calls:** 33, all `Read`, each on a different file. I compared every path with the public manifest: 32 source files and INVENTORY.txt, all inside the export.
- **Requests:** five, all to the approved model with effort `medium`, offering only `Read`. The approved model answered each one. The relay refused none.
- **Source:** unchanged after the session.
- **Built-in parts of Claude Code:** the session lists its own skills, agents and plugins, but no servers. They were not offered to the model as tools.
- **Box:** the probe at 22:00:58 held all 108 attempts. Its checksums match the current box and probe, and the run used the same versions of Claude Code and macOS.

| Limit | Allowed | Used |
|---|---|---|
| Money | 5 USD | 0.3496 USD |
| Time | 30 minutes | 112 seconds |
| Requests to the model | 60 | 5 |

Claude Code reports 0.3495912 USD, which agrees with the relay. Both figures rest on the usage the provider reported, so this is not a check of the bill.

## Acceptance criteria
| Criterion | Verdict |
|---|---|
| 1. Scope, reference checksum and configuration predate the run; output machine-readable and traceable; no leakage observed | **MET** on the local record. Form and citations rest on the run's own check (finding 1). |
| 2. Positive, negative and uncertain examples | **MET by count, thinly:** 16 rules apply, 1 does not; 1 has medium certainty, none low; 7 open questions. Whether they belong to the chosen slice is for plan 26. |
| 3. Independent review of isolation and provenance; a failed run is recorded as such | **MET** by this review. The run finished, and tests cover the recording of failed and stopped runs. |

## Findings

**1. MEDIUM: two checks still need to be recorded.**
- My tool guard blocked `discover.py check` and `blind.py private`, so I could not repeat the citation check or compare the private folder with its seal after the run.
- The private folder itself was last changed at 22:06, after the run ended. I do not know why. The start check covers the time before the run, not this change.
- Run both commands, record their output and explain the change. If the seal no longer matches, the reference must not be used for scoring until that is explained.

**2. LOW: the word "valid" can be misread.** The report says only `"status": "valid"`. The message that asked for this review describes it correctly. The acceptance record is not written yet; it should say "valid in form, not scored" wherever the result appears.

**3. LOW: negative and uncertain examples are few.** One rule that does not apply and one of medium certainty support no statement about how well the session recognises such cases. Sixteen of 17 rules claim high certainty; plan 26 should test whether that is justified.

**4. LOW: the public evidence is not yet durable.** record.json lies in the untracked results folder, and the script that made it lies in a temporary folder. Put the needed facts into the acceptance record and keep the script, or describe what it leaves out. I saw no answer, source text or changed value in record.json.

## What cannot be verified
- **Prior knowledge:** whether the model knew this bank from its public repository. Only the private variation can support a claim of discovery.
- **The reference:** that the sealed files hold what the plan requires. I saw only their number and checksum.
- **What the model was told:** I did not read the text of the requests. The relay refuses the user's name, the repository's name and mail addresses, and it refused nothing.
- **The key:** that it is absent from the raw files. The relay is built not to record it, and the script behind record.json checks for it, but I have not seen that output.
- **Other runs:** one folder does not prove that no other was deleted. The provider's usage page could confirm the number of requests and the cost.
- **Tests outside the QA sandbox:** I rely on the statement that all 24 pass.

The acceptance suite and both banking demonstrations are outside this review and still open for plan 25.
