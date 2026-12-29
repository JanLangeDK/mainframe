# Evaluation framework (Phase G)

Measures how well an AI configuration does representative mainframe engineering tasks, with deterministic checks.

## Parts
- `tasks/<id>-<slug>/task.json` (versioned): prompt, optional `setup` (prepares the starting state), `checks`
  (commands, exit 0 = pass; `kind` functional or regression), optional `answers` (file, required patterns,
  required `path:line` citations inside a line range), `mvs` (needs the mainframe). `{task}` in a command is the
  task folder. `oracle.py` is the reference solution; hidden inputs, expected results and checkers live here too.
- `variants.json`: how the agent is started. `noop`/`oracle` are scripted controls; `single`, `director`,
  `director-skills`, `director-skills-qa` are the four orchestration variants of Phase H.
- `scripts/evaluate.py` (`run`, `validate`, `report`); libraries `scripts/mflib/evaluate.py`, `evalmetrics.py`.

## One run
1. **Sandbox**: `git archive` of the base commit into `~/mainframe/eval-sandboxes/<run>`, without `evaluation/`.
   Task setup runs, then the result becomes the only commit of a new git repository: no history, so nothing the
   setup removed can be recovered with git, and no task data, oracle or checker is in the tree.
2. **Agent** in the sandbox with the prompt. Claude variants: headless `claude -p`, `--setting-sources project`
   (the lab's project settings, hooks, agents and skills; no user-level settings, skills or plugins),
   `--strict-mcp-config` (no MCP), `--permission-mode dontAsk` with an allowlist: file tools limited to the
   sandbox, Bash limited to the lab's test and build scripts (no shutdown, IPL, backup, console, reset, arbitrary
   `uv run`), reads and writes of the main checkout denied, `--max-budget-usd` per run. All subagents are forced
   onto the run's model (`CLAUDE_CODE_SUBAGENT_MODEL` + `_FORCE`), so a model comparison is not mixed with the agent
   definitions' own models. The four variants share prompt, tools, permissions and budget; they differ only in
   Agent/Skill availability and the orchestration instruction.
3. **Changes** (files, diff) are recorded; then `scripts/` and `tests/` (harness, cases, golden masters) are restored
   from the start commit, so a check cannot be passed by editing the checker or the expected results.
4. **Checks**, then for MVS tasks a **teardown** that rebuilds every banking program from a clean export of the
   base commit (the load library is shared).
5. `results/eval/<run>/run.json` (+ setup/agent/check/teardown logs, diff.patch, `sandbox-results/` = evidence the
   sandbox wrote, e.g. MVS job listings). The sandbox is removed. Any exception is recorded as `error`.

**MVS serialisation**: an MVS task holds `~/mainframe/.locks/experiment.lock` for the whole run; its processes carry
`MF_EXPERIMENT`. Every MVS tool (banktest, bank.py, compile, submit, regress, probe) takes the same lock unless it
runs inside that experiment, so a manual run waits for the experiment and vice versa. Each job submission also
takes the reader/printer lock. On an agent timeout its whole process group is killed. Bases older than the
experiment guard are refused.

## What a run records
Task id/version/category and a recursive hash of the task folder; variant and its definition; requested model and
the models the agent reports; base and start commits; the harness checkout's commit and dirty state; hashes of
CLAUDE.md + rules, agents, skills and project settings/hooks; Claude Code version, platform; setup, agent and check
seconds; from the agent's stream-json report: turns, API time (inference), tokens, client-side cost estimate,
result subtype (e.g. budget exceeded), tool calls and subagent calls by type (orchestration overhead), otherwise
"unavailable"; the actual bill is always "unavailable". Per check: pass, rc, seconds, [passed, total] cases.
Functional pass, regressions, files changed, protected changes reverted. MVS tasks: jobs started on MVS during the
agent phase and during the checks (from the hardcopy log), resubmitted job names, and MVS CPU seconds split into
compile, link and run (IEF374I in the listings). `harness_attempts` 1 and `human_interventions` 0 hold by
construction (one attempt per run; headless, no input channel). QA report text when the variant writes one.

## Validation of the tasks themselves
`uv run scripts/evaluate.py validate [TASK...]` runs each task with `noop` (must fail its functional checks) and
`oracle` (must pass everything); errors and failed teardowns also fail validation. A task whose checks do not
discriminate is not used. Re-validate after changing a task or the base.

## Limits
- Answer checks of explanation tasks (T03, T08) are pattern and citation rules: they show required facts and the
  right source lines are present, not that the explanation is good. Review answers before drawing conclusions.
- T04's ground truth is the deterministic analyser (Phase E, QA-reviewed). The analyser is in the sandbox: using it
  is legitimate tool use, and comparing variants on it measures that.
- T05 does not check that BKLOAD leaves the branch blank (BKLOAD already clears the record before filling it).
- In the QA variant the read-only qa agent cannot write files: the director writes EVAL-QA.md, so its content is
  relayed, not independent; `subagent_calls` shows whether qa ran at all.
- Token counts in the result cover the main agent; whether they include subagents depends on Claude Code.
- One run per configuration says little: repeat runs to see variance before comparing.
