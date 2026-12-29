# Evaluation framework (Phase G)

Measures how well an AI configuration does representative mainframe engineering tasks, with deterministic checks.

## Parts
- `tasks/<id>-<slug>/task.json` (versioned): prompt, optional `setup` (prepares the starting state in the worktree),
  `checks` (commands, exit 0 = pass; `kind` functional or regression), optional `answer` rules (file, required
  phrases, required `path:line` citations), optional `teardown`, `mvs` (needs the mainframe). `{task}` in a command
  is the task folder, which stays outside the worktree: hidden test data and reference solutions are not visible to
  the agent. `oracle.py` is the reference solution.
- `variants.json`: how the agent is started. `noop`/`oracle` are scripted controls; `single`, `director`,
  `director-skills`, `director-skills-qa` are the four orchestration variants of Phase H (headless Claude Code,
  `--permission-mode dontAsk` with an allowlist, `--max-budget-usd` per run; nothing is bypassed).
- `scripts/evaluate.py` (`run`, `validate`, `report`), library `scripts/mflib/evaluate.py`.

## One run
1. `git worktree add --detach` at the base commit under `~/mainframe/eval-worktrees/` (outside the repo).
2. Task setup, then a "task start" commit: every run of a task starts from the same tree, and the diff afterwards is
   the agent's change only.
3. The agent runs in the worktree with the prompt. MVS tasks hold `~/mainframe/.locks/experiment.lock` for the whole
   run (one MVS experiment at a time: they share HERC02.BANK.* data and the load library); every job submission
   also takes the global reader/printer lock. Offline tasks may run in parallel.
4. Checks, files changed, diff; teardown (MVS tasks rebuild the shared load library from the main checkout).
5. `results/eval/<run>/run.json` (+ agent stdout/stderr, check logs, diff.patch, and `worktree-results/`: the
   evidence written inside the worktree, e.g. MVS job output); the worktree is removed.

## What a run records
Task id/version/title and a hash of the task folder; variant and its definition; requested model and the models the
agent reports; base and start commits; hashes of CLAUDE.md + rules, agents and skills; Claude Code version and
platform; agent wall time, turns, API time, tokens and the client-side cost estimate (`total_cost_usd`) when the
agent reports them, otherwise "unavailable" (the actual bill is always "unavailable": nothing here can read it);
per-check pass, time and case counts; functional pass; regressions; files changed; retries (0: one attempt per
run); human interventions (0: headless runs have no input channel); the QA report when the variant writes one.
Development (agent) time, check time (compile + run on MVS or locally) and AI inference time (`duration_api_ms`)
are kept apart; MVS CPU per job is in the banktest/regress evidence the checks write.

## Validation of the tasks themselves
`uv run scripts/evaluate.py validate` runs every task with `noop` (must fail its functional checks) and `oracle`
(must pass everything). A task whose checks do not discriminate is not used.

## Limits
- Answer checks of explanation tasks (T03, T08) are keyword and citation rules: they prove the facts are present,
  not that the explanation is good. Review answers by hand or with QA before drawing conclusions from them.
- T04's ground truth is the deterministic analyser (Phase E, QA-reviewed), not an independent hand derivation.
- One run per configuration says little: repeat runs (`run` N times) to see variance before comparing.
