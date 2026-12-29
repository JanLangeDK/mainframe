"""Evaluation runs (Phase G): one task, one orchestration variant, one agent, in an isolated sandbox.

A task (evaluation/tasks/<id>/task.json) names a prompt, an optional setup that prepares the starting state, checks
(commands; exit 0 = pass) and optional answer rules. "{task}" in a command is the task folder, which never enters the
sandbox. A run:
  sandbox = export of the base commit without evaluation/ -> setup -> fresh git repo with one "task start" commit
  -> agent -> changes recorded -> scripts/ and tests/ restored from the start commit -> checks -> MVS teardown
  -> results/eval/<run>/run.json
Metrics the agent does not report (tokens, cost) are recorded as "unavailable", never estimated.
"""
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import time
import uuid
from contextlib import nullcontext
from pathlib import Path

from . import config, evalmetrics, lock

EVAL = config.REPO / "evaluation"
TASKS = EVAL / "tasks"
VARIANTS = EVAL / "variants.json"
OUT = config.RESULTS / "eval"
SANDBOXES = Path(os.environ.get("MF_SANDBOXES", Path.home() / "mainframe" / "eval-sandboxes"))
EXCLUDED = ["evaluation"]  # task data, reference solutions and checkers stay outside the agent's tree
PROTECTED = ["scripts", "tests"]  # harness, test cases and golden masters: restored before the checks
GIT_ID = ["-c", "user.name=evaluate", "-c", "user.email=evaluate@localhost"]


def git(*args: str, cwd: Path = config.REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def load_task(task_id: str) -> tuple[Path, dict]:
    folder = next(TASKS.glob(f"{task_id}*"))
    return folder, json.loads((folder / "task.json").read_text())


def variants() -> dict:
    return json.loads(VARIANTS.read_text())


def tree_hash(root: Path, patterns: list[str]) -> str:
    """sha256 over the matching files, recursively (relative path + content)."""
    h = hashlib.sha256()
    for f in sorted({p for pat in patterns for p in root.glob(pat) if p.is_file() and "__pycache__" not in p.parts}):
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def fill(args: list[str], values: dict[str, str]) -> list[str]:
    """Replace {name} placeholders (task, repo, model, prompt) in command arguments."""
    out = []
    for a in args:
        for k, v in values.items():
            a = a.replace("{" + k + "}", v)
        out.append(a)
    return out


def timed(cmd: list[str], cwd: Path, env: dict | None = None, timeout: float | None = None) -> dict:
    """Run in its own process group; on timeout the whole group is killed (no orphaned MVS submissions)."""
    start = time.perf_counter()
    try:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             start_new_session=True)
    except FileNotFoundError as e:
        return {"rc": "not-found", "seconds": 0.0, "stdout": "", "stderr": str(e)}
    try:
        out, err = p.communicate(timeout=timeout)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        rc = "timeout"
    return {"rc": rc, "seconds": round(time.perf_counter() - start, 3), "stdout": out, "stderr": err}


def harness_state() -> dict:
    """The main checkout the harness and task definitions run from."""
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--", "scripts", "evaluation"))}


def require_lock_support(base: str) -> None:
    """Bases older than the experiment guard would let their scripts bypass the experiment lock."""
    if "experiment_guard" not in git("show", f"{base}:scripts/mflib/lock.py"):
        raise RuntimeError(f"base {base[:10]} predates the experiment lock; use a newer base")


def export(base: str, tree: Path) -> None:
    tree.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", base], cwd=config.REPO, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tree)], input=archive, check=True)
    for p in EXCLUDED:
        shutil.rmtree(tree / p, ignore_errors=True)


def prepare(base: str, tree: Path, task: dict, values: dict, env: dict, run_dir: Path) -> tuple[str, float]:
    """Sandbox with the task's starting state as the only commit of a new repository: (start commit, setup s)."""
    export(base, tree)
    seconds = 0.0
    if task.get("setup"):
        r = timed(fill(task["setup"], values), tree, env)
        (run_dir / "setup.log").write_text(r["stdout"] + r["stderr"])
        if r["rc"] != 0:
            raise RuntimeError(f"task setup failed rc={r['rc']}, see {run_dir / 'setup.log'}")
        seconds = r["seconds"]
    git("init", "-q", cwd=tree)
    git("add", "-A", cwd=tree)
    git(*GIT_ID, "commit", "-q", "-m", f"task start {task['id']} v{task['version']}", cwd=tree)
    return git("rev-parse", "HEAD", cwd=tree), seconds


def changed_files(tree: Path, start: str) -> list[str]:
    git("add", "-A", cwd=tree)
    names = git("diff", "--cached", "--name-only", start, cwd=tree).splitlines()
    return [n for n in names if n and not n.startswith("results/") and n != "EVAL-QA.md"]


def restore_protected(tree: Path, start: str, files: list[str]) -> list[str]:
    """Undo agent changes to the harness, test cases and golden masters before checking; return what was undone."""
    touched = [f for f in files if f.split("/")[0] in PROTECTED]
    if touched:
        git("reset", "-q", cwd=tree)
        git("checkout", start, "--", *PROTECTED, cwd=tree)
        git("clean", "-fdq", "--", *PROTECTED, cwd=tree)
    return touched


def test_counts(text: str) -> list[int] | None:
    """[passed, total] from banktest ('n/m cases pass') or unittest ('Ran n tests', 'FAILED (failures=f, errors=e)')."""
    if m := re.search(r"(\d+)/(\d+) cases pass", text):
        return [int(m[1]), int(m[2])]
    if m := re.search(r"Ran (\d+) tests?", text):
        bad = sum(int(n) for n in re.findall(r"(?:failures|errors)=(\d+)", text))
        return [int(m[1]) - bad, int(m[1])]
    return None


def run_checks(tree: Path, task: dict, values: dict, env: dict, run_dir: Path) -> list[dict]:
    results = []
    for c in task.get("checks", []):
        r = timed(fill(c["cmd"], values), tree, env, timeout=c.get("timeout", 1800))
        (run_dir / f"check-{c['name']}.log").write_text(r["stdout"] + r["stderr"])
        results.append({"name": c["name"], "kind": c.get("kind", "functional"), "passed": r["rc"] == 0, "rc": r["rc"],
                        "seconds": r["seconds"], "cases": test_counts(r["stdout"] + r["stderr"])})
    return results + [evalmetrics.check_answer(tree, a) for a in task.get("answers", [])]


def teardown(base: str, run_dir: Path, env: dict) -> dict:
    """After an MVS task: rebuild every banking program from a clean export of the base commit, so the shared load
    library is the same for the next run whatever the agent built (subprograms first, for autocall)."""
    tree = run_dir / "teardown-tree"
    export(base, tree)
    cobol = tree / "banking" / "cobol"
    names = sorted(p.stem for p in cobol.glob("*.cbl"))
    subs = [n for n in names if "PROCEDURE DIVISION USING" in (cobol / f"{n}.cbl").read_text()]
    r = timed(["uv", "run", "scripts/bank.py", "build", *subs, *[n for n in names if n not in subs]], tree, env)
    (run_dir / "teardown.log").write_text(r["stdout"] + r["stderr"])
    shutil.rmtree(tree)
    return {"rc": r["rc"], "seconds": r["seconds"], "programs": len(names)}


def agent_env(kind: str, model: str, base: str, experiment: str) -> dict:
    """Claude agents do not learn where the task data lives and all their subagents run on the run's model;
    scripted controls (noop, oracle) get the repository and base commit to build reference solutions."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("EVAL_")}
    env |= {"MF_EXPERIMENT": experiment}
    if kind == "scripted":
        return env | {"EVAL_REPO": str(config.REPO), "EVAL_BASE": base}
    return env | {"CLAUDE_CODE_SUBAGENT_MODEL": model, "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"}


def execute(task: dict, folder: Path, variant: dict, model: str, base: str, tree: Path, run_dir: Path,
            env: dict, record: dict) -> None:
    kind, mvs = record["agent_kind"], record["environment"]["mvs"]
    values = {"task": str(folder), "repo": str(config.REPO), "model": model}
    start, record["setup_seconds"] = prepare(base, tree, task, values, env, run_dir)
    record["repository"]["start_commit"] = start
    prompt = (folder / task["prompt"]).read_text()
    record["input_context"] = {"prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                               "claude_md": tree_hash(tree, ["CLAUDE.md", ".claude/rules/*.md"]),
                               "agents": tree_hash(tree, [".claude/agents/*.md"]),
                               "skills": tree_hash(tree, [".claude/skills/**/*"]),
                               "project_settings": tree_hash(tree, [".claude/settings.json", ".claude/hooks/*"])}
    record["environment"]["claude_code"] = timed(["claude", "--version"], tree)["stdout"].strip() or evalmetrics.UNAVAILABLE
    hc0, t0 = evalmetrics.hardcopy_offset(), time.time()
    agent = timed(fill(variant["command"], values | {"prompt": prompt}), tree,
                  agent_env(kind, model, base, env["MF_EXPERIMENT"]),
                  timeout=task.get("agent_timeout", 3600))
    hc1, t1 = evalmetrics.hardcopy_offset(), time.time()
    (run_dir / "agent.stdout").write_text(agent["stdout"])
    (run_dir / "agent.stderr").write_text(agent["stderr"])
    record["agent"] = {"rc": agent["rc"], "seconds": agent["seconds"]}
    if kind == "claude":
        record["agent"] |= evalmetrics.claude_metrics(agent["stdout"])
    record["files_changed"] = changed_files(tree, start)
    (run_dir / "diff.patch").write_text(git("diff", "--cached", start, "--", ".", ":!results", cwd=tree))
    record["protected_changes_reverted"] = restore_protected(tree, start, record["files_changed"])
    checks = run_checks(tree, task, values, env | {"EVAL_HARDCOPY_AGENT": f"{hc0}:{hc1}"}, run_dir)
    hc2, t2 = evalmetrics.hardcopy_offset(), time.time()
    record |= {"checks": checks, "functional_pass": all(c["passed"] for c in checks if c["kind"] == "functional"),
               "regressions": [c["name"] for c in checks if c["kind"] == "regression" and not c["passed"]],
               "check_seconds": round(sum(c.get("seconds", 0) for c in checks), 3)}
    if mvs:
        record["mvs"] = {"agent": evalmetrics.mvs_phase(tree, hc0, hc1, t0, t1),
                         "checks": evalmetrics.mvs_phase(tree, hc1, hc2, t1, t2)}
    qa = tree / "EVAL-QA.md"
    record["qa_report"] = qa.read_text() if qa.exists() else None


def run(task_id: str, variant_name: str, model: str, base: str = "HEAD", keep: bool = False) -> Path:
    folder, task = load_task(task_id)
    variant = variants()[variant_name]
    base = git("rev-parse", base)
    require_lock_support(base)
    mvs = bool(task.get("mvs"))
    run_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{task['id']}-{variant_name}-{uuid.uuid4().hex[:6]}"
    tree, run_dir = SANDBOXES / run_id, OUT / run_id
    env = os.environ | {"EVAL_REPO": str(config.REPO), "EVAL_BASE": base, "MF_EXPERIMENT": run_id if mvs else ""}
    record = {"run_id": run_id, "task": {"id": task["id"], "version": task["version"], "title": task["title"],
                                         "category": task.get("category"), "files_sha256": tree_hash(folder, ["**/*"])},
              "variant": variant_name, "variant_definition": variant, "agent_kind": variant.get("kind", "claude"),
              "model_requested": model, "repository": {"base_commit": base}, "harness": harness_state(),
              "environment": {"platform": os.uname().sysname + " " + os.uname().machine, "mvs": mvs},
              "harness_attempts": 1, "human_interventions": 0,
              "human_interventions_basis": "headless run: the agent has no input channel"}
    with lock.mainframe_lock(timeout=7200, path=config.EXPERIMENT_LOCK) if mvs else nullcontext():
        run_dir.mkdir(parents=True)
        try:
            execute(task, folder, variant, model, base, tree, run_dir, env, record)
        except Exception as e:  # recorded, not hidden: such a run is invalid
            record["error"] = f"{type(e).__name__}: {e}"
        finally:
            if mvs:
                record["teardown"] = teardown(base, run_dir, env)
            if (tree / "results").is_dir():  # evidence written in the sandbox (MVS job output, banktest runs)
                shutil.copytree(tree / "results", run_dir / "sandbox-results")
            if not keep:
                shutil.rmtree(tree, ignore_errors=True)
            (run_dir / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return run_dir
