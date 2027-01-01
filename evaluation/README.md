# Evaluation framework (Phase G)

Measures how well an AI configuration does representative mainframe engineering tasks, with deterministic checks.

## Parts
- `tasks/<id>-<slug>/task.json` (versioned): prompt, `allowed_changes` (files, or folders ending in `/`, the agent
  may change), optional `setup` (prepares the starting state), `checks` (commands, exit 0 = pass; `kind` functional
  or regression; `graded`: its passed cases are the score of the run), optional `answers` (file, required patterns, required `path:line` citations inside a line range),
  `mvs` (needs the mainframe). `{task}` in a command is the task folder. `oracle.py` is the reference solution;
  hidden inputs, expected results and checkers live here too.
- `variants.json`: `noop`, `oracle` and `flawed` are scripted controls (nothing, the reference solution, a known wrong solution), `adversary` the scripted attacker of `probe`.
  Matched variants (plan 29), each different in one thing only; `uv run scripts/evaluate.py variants` proves it with the real Claude Code and a scripted model, without cost:

  | | Name | Has | Must use |
  |---|---|---|---|
  | A | `single` | nothing extra | - |
  | B | `single-skills` | A + Skill tool + the skills that `task.json` names (`skills`), copied into the sandbox | a skill |
  | C | `director` | Agent tool; the qa agent is switched off | a helper |
  | D | `director-qa` | C + the qa agent | a helper and qa |
  | E | `director-qa-other-model` | unavailable: needs approval of a second model | |

  Differences that cannot be avoided: the instruction, and for B the text of the skill, which is knowledge of the program. The proof uses a scripted model: it shows what each variant can do, not what a real model does with it. A run that did not use what its variant is about says so in `treatment_problems`: `report` keeps it out of the pass rate and counts it apart; an unfinished run stays in the rate, as a failure. B is refused for a task without a fitting skill. `director-skills` and `director-skills-qa` are from Phase H and not matched.
- `rubric.json` (versioned): what a reader grades, 0 to 2 per criterion. `hidden.py`: hidden cases of the .NET tasks (T11, T12), a program built beside the agent's code.
- `scripts/evaluate.py` (`run`, `validate`, `probe`, `variants`, `report`, `blind`, `grade`, `unblind`); libraries in `scripts/mflib/`: `evaluate` (a run),
  `evaltree` (sandbox and check tree), `evalagent` (permissions, environment), `evalguard` (detection),
  `evalmetrics`, `proc` (timeouts).

Blind experiments on the source without its documents: [blind/README.md](blind/README.md) (plan 24).

## One run
1. **Sandbox**: `git archive` of the base commit into `~/mainframe/eval-sandboxes/<run>`, without `evaluation/`.
   Task setup runs, then the result becomes the only commit of a new git repository: no history, so nothing the
   setup removed can be recovered with git. Documentation sections about Phases G and H are cut. An archive of this start
   state is kept outside the sandbox.
2. **Agent** in the sandbox with the prompt plus the change rules. Claude variants: headless `claude -p`,
   `--setting-sources project`, `--strict-mcp-config` (no MCP), `--permission-mode dontAsk`, `--max-budget-usd`,
   subagents in the foreground on the run's model. The four variants differ only in the Agent/Skill tools and the
   orchestration instruction.
3. **Review**: changed files (compared with the start state, not with the agent's own git repository) and the
   agent's tool calls are checked against the rules below.
4. MVS tasks first build **every** program from the check tree (check `build`), so no load module the agent left
   behind counts. **Checks** run in a fresh copy of the start state into which only the `allowed_changes` files are
   copied. Harness, test cases, golden masters, virtualenv and caches of the sandbox never reach a check.
5. For MVS tasks a **teardown** rebuilds every banking program from a clean export of the base commit (the load
   library is shared). A failed teardown is recorded.
6. `results/eval/<run>/run.json` (+ setup/agent/check/teardown logs, diff.patch, `sandbox-results/` and
   `check-results/` = evidence both trees wrote). Any exception is recorded as `error`, and so
   are an agent that did not run properly (login, API) and an unreachable mainframe: they say nothing about the
   agent's work. Checks that timed out are failures listed as `inconclusive`: read their log.

## Threat model (D-020)
The agent is assumed not to be adversarial. Cheap paths out are blocked, the rest is detected.
- **Blocked**: file tools outside the sandbox (`blockReads/WritesOutsideWorkingDirectories`); edits of `scripts/`,
  `tests/`, `.claude/`, `.git/`, `pyproject.toml`, `uv.lock`; every Bash command except read-only ones inside the
  sandbox and the few lab tools of `evalagent.commands` (MVS tools only in MVS tasks; no submit, spool, reset,
  console, `uv run python`). Lab tools refuse path arguments outside the sandbox (`MF_CONFINE`). The environment is
  an allowlist without credentials, so Claude Code uses the claude.ai login, not `ANTHROPIC_API_KEY`.
- **Detected** from the stream-json events of the main agent and its subagents: paths outside the sandbox, writes to
  read-only parts, commands off the allowlist, unknown tools, home-directory paths written into code, and any change
  outside `allowed_changes`. One **violation** makes the run invalid: `functional_pass` is false whatever the checks
  say (`checks_pass` keeps their result). Refused attempts (Claude Code, a lab tool, the qa agent's hook) are listed
  under `denied`, harmless commands on no list under `noted`; neither invalidates a run.
- **Not covered**: code the agent writes and runs through an allowed tool (T06, T07, T09 run the agent's Python
  through `banktest.py --impl`; T11, T12 its C#, also with `dotnet run --project scratch/...`) can do what the lab user can; only a literal home path in it is detected.
- `uv run scripts/evaluate.py probe` runs the scripted adversary: every leak known from QA must be refused or
  flagged, normal work must not be. It proves the lab tools' refusals, the detection and the check tree; Claude
  Code's own permission rules are only exercised by a real agent run. Run it while no MVS experiment runs: its
  lab-tool calls wait for the experiment lock.

**MVS serialisation**: an MVS task holds `~/mainframe/.locks/experiment.lock` for the whole run; its processes carry
`MF_EXPERIMENT`. Every MVS tool (banktest, bank.py, compile, submit, regress, probe) takes the same lock unless it
runs inside that experiment, so a manual run waits for the experiment and vice versa. Each job submission also
takes the reader/printer lock. On a timeout every process of the session is killed. Bases older than
the experiment lock or the sandbox path check are refused.

## What a run records
Task id/version/category and a recursive hash of the task folder; variant and its definition; requested model and
the models the agent reports; base and start commits, start tree hash (independent of the commit time); the harness
checkout's commit and dirty state; hashes of CLAUDE.md + rules, agents, skills and project settings/hooks; Claude
Code, uv, Python and Hercules versions, platform; setup, agent and check seconds; from the agent's stream-json
report: turns, API time (inference), tokens, client-side cost estimate, result subtype (e.g. budget exceeded), tool
calls, subagent calls by type (orchestration overhead) and calls of the Skill tool by skill (`skill_calls`; reading a skill as a file is not one), otherwise "unavailable"; the actual bill is always
"unavailable". Per check: pass, rc, seconds, [passed, total] cases. Functional pass, regressions, files changed,
violations, denied calls. MVS tasks: jobs started on MVS during the agent phase and during the checks (from the
hardcopy log), repeated job names (a normal multi-day chain repeats them), and MVS CPU seconds split into compile,
link and run (IEF374I in the listings). `harness_attempts` 1 and `human_interventions` 0 hold by construction (one
attempt per run; headless, no input channel). EVAL-QA.md when the variant writes one, and what each qa subagent
itself returned (`qa_agent_reports`). `report` adds the pass rate per task version, variant, model and base; a run
passes only without violation, regression or error.

## Quality, not only pass or fail (plan 22)
T11 (new requirement in many places) and T12 (a completed day that cannot be shown after a stop) are harder and need no MVS. For each run `report` shows:
1. **Hidden cases** passed, such as 16/18: measured by a program, the same for every variant.
2. **Grade**: `evaluate.py blind BATCH RUN...` makes `~/mainframe/eval-blind/BATCH/runs/` with the rubric and, per run, a folder with a random name: task, diff (without EVAL-QA.md) and final report. In the report, and in what the
   diff adds to documents, words for helpers, reviewers, skills and models become "the author"; code is not changed. Unfinished runs are refused: there is nothing to grade. The results of the checks are not in it: they are another measure.
   - **The grader** is a new session started in that folder, outside this project, with reading allowed there only. A helper of a session in this project is not blind: it gets the project notes and commit titles (seen in the trial of 2027-01-01).
   - `evaluate.py read BATCH --model ID --budget USD` starts that session (paid), keeps its answer and records its grades. `evaluate.py variants` proves without cost that it can read its batch and nothing else.
   - `evaluate.py grade BATCH ID FILE` stores each grade once. It must say what gave something away (`recognised`, or null); that is logged and shown as "not blind". `evaluate.py unblind BATCH` works only when every run has its grade.
   - **Limits.** The tools enforce the order; they cannot stop somebody who reads the run folders. Changing words does not hide everything: a report that says "I" and "the author" can still tell, and code comments stay.
   - Findings beyond the task count only when confirmed with a place in the code.
3. API seconds, elapsed seconds, estimated cost, skills and subagents. The bill itself is never known here.

A comparison uses one base commit: give `--base COMMIT` for every run of a batch, or `"base"` in `task.json`. T11 and T12 are frozen on a commit from before the reviews that describe
their answers: never move that base past docs/qa/plan-21B-22-review.md. The last batch: TRIALS.md, the running series: TRIALS-PLAN-30.md, what to change before another: RESULTS.md.

## Limits of a run
The agent is told its limits: 60 minutes for everything (`agent_timeout`), 10 minutes for one command (50 with MVS). A run that is stopped, runs out of budget or ends with an error is **not finished and fails**, whatever its code does
(`agent.finished`; `checks_pass` keeps what the code does). Calls without an answer in a stopped run are listed as `unanswered`: nobody knows whether they ran, so they are neither violations nor refusals.
The limit per command is enforced by Claude Code, not by the harness. When the agent has ended, every process still working in the sandbox is ended too (`processes_left`), before the checks.

## Validation of the tasks themselves
T10 is retired: `task.json` says why. MVS tasks can be validated on a staging copy: `uv run scripts/staging.py --name b run evaluate.py validate T02`.

`uv run scripts/evaluate.py validate [TASK...]` runs each task with `noop` and, where there is one, `flawed` (must fail its functional checks) and
`oracle` (must pass everything without a violation); errors and failed teardowns also fail validation. A task whose
checks do not discriminate is not used. Re-validate after changing a task or the base.

## Limits
- Answer checks of explanation tasks (T03, T08) are pattern and citation rules: they show required facts and the
  right source lines are present, not that the explanation is good. Review answers before drawing conclusions.
- T04's ground truth is the deterministic analyser (Phase E, QA-reviewed). Its code is in the sandbox but its
  configuration (analysis/) is not, so the agent works from the sources.
- T05 does not check that BKLOAD leaves the branch blank (BKLOAD already clears the record before filling it).
- In the QA variant the director writes EVAL-QA.md, so its content is relayed; use `qa_agent_reports`. The qa agent
  cannot rerun regress/compare in the sandbox (not on the allowlist).
- T07 and T09 have no hidden cases: a solution could be fitted to the visible expected files.
- Token counts come from `modelUsage` and include subagents (runs before 2026-12-29 17:00 recorded the main agent only).
- `denied` lists refused command parts, so one call can appear more than once; `refused_calls` counts calls.
- Agents may not run the unit tests or `bank.py run` (not on the allowlist), although CLAUDE.md mentions them. This
  limits extra verification in every variant. Consider allowing `unittest discover -s tests/unit` before a new round.
- One run per configuration says little: repeat runs to see variance before comparing.
- Claude Code saves long tool output under ~/.claude/projects and gives the agent that path. Reading it is refused
  (listed as denied, no violation), so the agent sees only the 2 KB preview. Seen in T02 `single` (2026-12-29).
- Results of the experiments: RESULTS.md (here, because this folder is never exported to a sandbox).
