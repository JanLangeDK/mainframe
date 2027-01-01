"""Evaluation runs (Phase G): one task, one orchestration variant, one agent, in an isolated sandbox.

A task (evaluation/tasks/<id>/task.json) names a prompt, the paths the agent may change (allowed_changes), an optional
setup that prepares the starting state, checks (commands; exit 0 = pass) and optional answer rules. "{task}" in a
command is the task folder, which never enters the sandbox. A run:
  sandbox (evaltree) -> setup -> start commit -> agent (evalagent) -> changes recorded, tool calls reviewed (evalguard)
  -> checks in a clean copy of the start state plus the allowed changes -> MVS teardown -> results/eval/<run>/run.json
A run with a violation (D-020) is invalid and counts as failed. Metrics the agent does not report (tokens, cost) are
recorded as "unavailable", never estimated.
"""
import hashlib
import json
import os
import re
import shutil
import time
import uuid
from contextlib import nullcontext
from pathlib import Path

from . import config, evalagent, evalguard, evalmetrics, jobs, lock
from .evaltree import changes, clean_copy, commit_all, export, git, overlay, split_changes
from .proc import kill_inside, timed

EVAL = config.REPO / "evaluation"
TASKS = EVAL / "tasks"
VARIANTS = EVAL / "variants.json"
OUT = config.RESULTS / "eval"
SANDBOXES = Path(os.environ.get("MF_SANDBOXES", Path.home() / "mainframe" / "eval-sandboxes"))
SETUP_TIMEOUT = BUILD_TIMEOUT = 1800
UNREACHABLE, INCONCLUSIVE = jobs.INFRA, (jobs.TIMEOUT, "timeout")  # check exit codes that are not a verdict


def checks_dir(tree: Path) -> Path:
    return tree.with_name(tree.name + "-checks")


def load_task(task_id: str) -> tuple[Path, dict]:
    folder = next(TASKS.glob(f"{task_id}*"))
    return folder, json.loads((folder / "task.json").read_text())


class Refused(ValueError):
    """The run is not started, for a reason the person can act on."""


def task_text(task_id: str) -> str:
    folder, task = load_task(task_id)
    return (folder / task["prompt"]).read_text()


def variants() -> dict:
    return json.loads(VARIANTS.read_text())


def tree_hash(root: Path, patterns: list[str]) -> str:
    """sha256 over the matching files, recursively (relative path + content)."""
    h = hashlib.sha256()
    for f in sorted({p for pat in patterns for p in root.glob(pat) if p.is_file() and "__pycache__" not in p.parts}):
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def fill(args: list[str], values: dict[str, str]) -> list[str]:
    """Replace {name} placeholders in command arguments."""
    out = []
    for a in args:
        for k, v in values.items():
            a = a.replace("{" + k + "}", v)
        out.append(a)
    return out


def harness_state() -> dict:
    """The main checkout the harness and task definitions run from."""
    return {"commit": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--", "scripts", "evaluation"))}


def tool_versions(cwd: Path, env: dict) -> dict:
    """Version line of every tool a result can depend on."""
    cmds = {"claude_code": ["claude", "--version"], "uv": ["uv", "--version"],
            "python": ["uv", "run", "python", "--version"], "hercules": [config.HERCULES_BIN, "--version"]}
    runs = {name: timed(cmd, cwd, env, timeout=60) for name, cmd in cmds.items()}
    return {name: next(iter(r["stdout"].strip().splitlines()), evalmetrics.UNAVAILABLE)
            for name, r in runs.items()}


def require_guards(base: str) -> None:
    """Bases older than the experiment lock or the sandbox path check would let their scripts bypass them."""
    for path, name in (("scripts/mflib/lock.py", "experiment_guard"), ("scripts/mflib/config.py", "sandbox_path")):
        if name not in git("show", f"{base}:{path}"):
            raise RuntimeError(f"base {base[:10]} has no {name}; use a newer base")


def prepare(base: str, tree: Path, task: dict, variant: dict, values: dict, env: dict, run_dir: Path) -> tuple[str, str, float]:
    """Sandbox with the task's starting state, archived in run_dir: (start commit, tree hash, setup seconds)."""
    export(base, tree)
    seconds = 0.0
    if task.get("setup"):
        r = timed(fill(task["setup"], values), tree, env, timeout=SETUP_TIMEOUT)
        (run_dir / "setup.log").write_text(r["stdout"] + r["stderr"])
        if r["rc"] != 0:
            raise RuntimeError(f"task setup failed rc={r['rc']}, see {run_dir / 'setup.log'}")
        seconds = r["seconds"]
    for name in task.get("skills", []) if "Skill" in variant.get("tools", []) else []:  # newer than the base of the task
        shutil.copytree(config.REPO / ".claude/skills" / name, tree / ".claude/skills" / name, dirs_exist_ok=True)
    commit, tree_id = commit_all(tree, f"task start {task['id']} v{task['version']}")
    git("archive", "-o", str(run_dir / "start.tar"), "HEAD", cwd=tree)
    return commit, tree_id, seconds


def test_counts(text: str) -> list[int] | None:
    """[passed, total] from banktest ('n/m cases pass') or unittest ('Ran n tests', 'FAILED (failures=f, errors=e)')."""
    if m := re.search(r"(\d+)/(\d+) cases pass", text):
        return [int(m[1]), int(m[2])]
    if m := re.search(r"Ran (\d+) tests?", text):
        bad = sum(int(n) for n in re.findall(r"(?:failures|errors)=(\d+)", text))
        return [int(m[1]) - bad, int(m[1])]
    return None


def run_checks(tree: Path, task: dict, values: dict, env: dict, run_dir: Path) -> list[dict]:
    """The task's checks; MVS tasks first build all programs from the check tree, whatever the agent left in the
    load library."""
    results = []
    if task.get("mvs"):
        b = build_programs(tree, env, run_dir / "check-build.log")
        results.append({"name": "build", "kind": "functional", "passed": b["rc"] == 0, "rc": b["rc"],
                        "seconds": b["seconds"], "cases": None})
    for c in task.get("checks", []):
        r = timed(fill(c["cmd"], values), tree, env, timeout=c.get("timeout", 1800))
        (run_dir / f"check-{c['name']}.log").write_text(r["stdout"] + r["stderr"])
        results.append({"name": c["name"], "kind": c.get("kind", "functional"), "passed": r["rc"] == 0, "rc": r["rc"],
                        "seconds": r["seconds"], "graded": c.get("graded", False), "cases": test_counts(r["stdout"] + r["stderr"])})
    return results + [evalmetrics.check_answer(tree, a) for a in task.get("answers", [])]


def build_programs(tree: Path, env: dict, log: Path) -> dict:
    """Build every banking program of `tree` into the shared load library, subprograms first (autocall)."""
    cobol = tree / "banking" / "cobol"
    names = sorted(p.stem for p in cobol.glob("*.cbl"))
    subs = [n for n in names if "PROCEDURE DIVISION USING" in (cobol / f"{n}.cbl").read_text()]
    timed(["uv", "run", str(config.REPO / "scripts/bank.py"), "compress"], tree, env | {"MF_RESULTS": str(config.RESULTS)}, timeout=BUILD_TIMEOUT)  # several full builds in a row fill the library
    r = timed(["uv", "run", "scripts/bank.py", "build", *subs, *[n for n in names if n not in subs]], tree, env,
              timeout=BUILD_TIMEOUT)
    log.write_text(r["stdout"] + r["stderr"])
    return {"rc": r["rc"], "seconds": r["seconds"], "programs": len(names)}


def teardown(base: str, run_dir: Path, env: dict) -> dict:
    """After an MVS task: the base commit's programs again, so the next run starts from the same load library."""
    tree = run_dir / "teardown-tree"
    try:
        export(base, tree)
        return build_programs(tree, env, run_dir / "teardown.log")
    except Exception as e:  # recorded: the next MVS run would start from an unknown load library
        return {"rc": "error", "error": f"{type(e).__name__}: {e}"}
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def run_agent(task: dict, variant: dict, model: str, text: str, values: dict, tree: Path, env: dict, budget: str) -> dict:
    """Start the variant's agent and wait for it. Controls (noop, oracle) get the repository and base commit to build
    reference solutions; an agent and the scripted adversary do not learn where the task data lives."""
    if variant["kind"] != "control":
        env = evalagent.agent_env({k: v for k, v in env.items() if not k.startswith("EVAL_")}, model, tree, task)
    cmd = (evalagent.command(variant, task, model, tree, text, budget) if variant["kind"] == "claude"
           else fill(variant["command"], values))
    return timed(cmd, tree, env, timeout=task.get("agent_timeout", evalagent.AGENT_SECONDS))


def input_context(tree: Path, text: str) -> dict:
    """Hashes of everything that instructs the agent."""
    return {"prompt_sha256": hashlib.sha256(text.encode()).hexdigest()[:16],
            "claude_md": tree_hash(tree, ["CLAUDE.md", ".claude/rules/*.md"]),
            "agents": tree_hash(tree, [".claude/agents/*.md"]),
            "skills": tree_hash(tree, [".claude/skills/**/*"]),
            "project_settings": tree_hash(tree, [".claude/settings.json", ".claude/hooks/*"])}


def build_check_tree(tree: Path, tree_id: str, allowed_changes: list[str], run_dir: Path, record: dict) -> list[str]:
    """Start state plus the allowed changes; records changed files and diff, returns the changes not allowed."""
    checks_tree = checks_dir(tree)
    if clean_copy(run_dir / "start.tar", checks_tree) != tree_id:
        raise RuntimeError("the check tree differs from the start commit")
    record["files_changed"], diff = changes(tree, checks_tree)
    (run_dir / "diff.patch").write_text(diff + "\n")
    allowed, other = split_changes(tree, record["files_changed"], allowed_changes)
    overlay(tree, checks_tree, allowed)
    return other


def score(checks: list[dict]) -> str:
    """Share of the hidden cases that pass, over the graded checks; "-" when the task has none."""
    graded = [c["cases"] or [0, 0] for c in checks if c.get("graded")]
    return f"{sum(p for p, _ in graded)}/{sum(n for _, n in graded)}" if graded else "-"


def verdict(checks: list[dict], violations: list[str], finished: bool) -> dict:
    passed = all(c["passed"] for c in checks if c["kind"] == "functional")
    return {"checks_pass": passed, "score": score(checks), "functional_pass": passed and finished and not violations,
            "regressions": [c["name"] for c in checks if c["kind"] == "regression" and not c["passed"]],
            "inconclusive": [c["name"] for c in checks if c.get("rc") in INCONCLUSIVE],
            "check_seconds": round(sum(c.get("seconds", 0) for c in checks), 3)}


def execute(task: dict, folder: Path, variant: dict, model: str, base: str, tree: Path, run_dir: Path,
            env: dict, record: dict) -> None:
    kind, checks_tree = record["agent_kind"], checks_dir(tree)
    values = {"task": str(folder), "eval": str(EVAL)}
    start, tree_id, record["setup_seconds"] = prepare(base, tree, task, variant, values, env, run_dir)
    record["repository"] |= {"start_commit": start, "start_tree": tree_id}
    text = evalagent.prompt((folder / task["prompt"]).read_text(), task)
    record["input_context"] = input_context(tree, text)
    record["environment"] |= tool_versions(tree, env)
    before, t0 = evalmetrics.log_offsets(), time.time()
    agent = run_agent(task, variant, model, text, values, tree, env, record["budget_usd"])
    after, t1 = evalmetrics.log_offsets(), time.time()
    (run_dir / "agent.stdout").write_text(agent["stdout"])
    (run_dir / "agent.stderr").write_text(agent["stderr"])
    record["agent"] = {"rc": agent["rc"], "seconds": agent["seconds"], "finished": evalmetrics.finished(agent)}
    if kind != "control":
        record["agent"] |= evalmetrics.claude_metrics(agent["stdout"])  # kept for failed runs too: they cost money
    record["agent"]["processes_left"] = kill_inside(tree)
    review = {"violations": [], "denied": [], "noted": [], "unanswered": []}
    if kind != "control":
        record["treatment_problems"] = evalagent.treatment(variant, *evalguard.carried_out(evalmetrics.events(agent["stdout"])))
        if failure := evalmetrics.agent_failure(agent):
            raise RuntimeError(failure)
        review = evalguard.review(evalmetrics.events(agent["stdout"]), tree, evalagent.commands(task),
                                  evalagent.tools(variant), stopped=not record["agent"]["finished"])
    other = build_check_tree(tree, tree_id, task["allowed_changes"], run_dir, record)
    record["violations"] = review["violations"] + [f"change outside allowed_changes: {f}" for f in other]
    record |= {"denied": review["denied"], "noted": review["noted"], "unanswered": review["unanswered"]}
    checks = run_checks(checks_tree, task, values, env | evalmetrics.window_env(before, after), run_dir)
    record["checks"] = checks
    if any(c.get("rc") == UNREACHABLE for c in checks):
        raise RuntimeError("mainframe unreachable during the checks: " + ", ".join(c["name"] for c in checks))
    end, t2 = evalmetrics.log_offsets(), time.time()
    record |= verdict(checks, record["violations"], record["agent"]["finished"])
    if record["environment"]["mvs"]:
        record["mvs"] = {"agent": evalmetrics.mvs_phase(tree, before, after, t0, t1),
                         "checks": evalmetrics.mvs_phase(checks_tree, after, end, t1, t2)}
    qa = tree / "EVAL-QA.md"
    record["qa_report"] = qa.read_text() if qa.exists() else None


def collect(tree: Path, run_dir: Path, keep: bool) -> None:
    """Keep the evidence both trees wrote (MVS job output, banktest runs), then remove them."""
    for t, name in ((tree, "sandbox-results"), (checks_dir(tree), "check-results")):
        if (t / "results").is_dir():
            shutil.copytree(t / "results", run_dir / name)
        if not keep:
            shutil.rmtree(t, ignore_errors=True)
    (run_dir / "start.tar").unlink(missing_ok=True)


def run(task_id: str, variant_name: str, model: str, base: str | None = None, keep: bool = False,
        budget: str = evalagent.BUDGET_USD) -> Path:
    folder, task = load_task(task_id)
    if "retired" in task:
        raise Refused(f"{task_id} is retired: {task['retired']}")
    variant = variants()[variant_name]
    if "unavailable" in variant:
        raise Refused(f"{variant_name} is unavailable: {variant['unavailable']}")
    if "skill" in variant.get("must_use", []) and not task.get("skills"):
        raise Refused(f"{task_id} names no skill that fits it, so {variant_name} would be the same as single")
    mvs = bool(task.get("mvs"))
    if mvs and config.IS_NORMAL:
        raise Refused(f"{task_id} builds programs and deletes test data: only on a staging copy (uv run scripts/staging.py --name b run evaluate.py ...). Nothing was changed.")
    base = git("rev-parse", base or task.get("base", "HEAD"))
    require_guards(base)
    run_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{task['id']}-{variant_name}-{uuid.uuid4().hex[:6]}"
    tree, run_dir = SANDBOXES / run_id, OUT / run_id
    env = evalagent.base_env(config.REPO) | {"EVAL_REPO": str(config.REPO), "EVAL_BASE": base,
                                             "MF_EXPERIMENT": run_id if mvs else ""}
    record = {"run_id": run_id, "task": {"id": task["id"], "version": task["version"], "title": task["title"],
                                         "category": task.get("category"), "files_sha256": tree_hash(folder, ["**/*"])},
              "variant": variant_name, "variant_definition": variant, "agent_kind": variant["kind"],
              "model_requested": model, "budget_usd": budget, "repository": {"base_commit": base}, "harness": harness_state(),
              "environment": {"platform": os.uname().sysname + " " + os.uname().machine, "mvs": mvs},
              "harness_attempts": 1, "human_interventions": 0,
              "human_interventions_basis": "headless run: the agent has no input channel"}
    with lock.mainframe_lock(timeout=7200, path=config.EXPERIMENT_LOCK) if mvs else nullcontext():
        if mvs:
            jobs.refuse_if_unresolved(task_id)  # before any paid work
        run_dir.mkdir(parents=True)
        try:
            execute(task, folder, variant, model, base, tree, run_dir, env, record)
        except Exception as e:  # recorded, not hidden: such a run is invalid
            record["error"] = f"{type(e).__name__}: {e}"
        finally:
            if mvs:
                record["teardown"] = teardown(base, run_dir, env)
            (run_dir / "run.json").write_text(json.dumps(record, indent=1) + "\n")
            collect(tree, run_dir, keep)
    return run_dir
