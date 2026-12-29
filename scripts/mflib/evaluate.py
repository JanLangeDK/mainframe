"""Evaluation runs (Phase G): one task, one orchestration variant, one agent, in an isolated git worktree.

A task (evaluation/tasks/<id>/task.json; "{task}" in its commands = that folder) names a prompt, an optional setup that prepares the starting state, checks
(deterministic commands; exit 0 = pass) and optional answer rules for explanation tasks. A run:
  worktree at the base commit -> setup -> "task start" commit -> agent -> checks -> diff -> results/eval/<run>/run.json
Metrics the agent does not report (tokens, cost) are recorded as "unavailable", never estimated by this code.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from contextlib import nullcontext
from pathlib import Path

from . import config, lock

EVAL = config.REPO / "evaluation"
TASKS = EVAL / "tasks"
VARIANTS = EVAL / "variants.json"
OUT = config.RESULTS / "eval"
WORKTREES = Path(os.environ.get("MF_WORKTREES", Path.home() / "mainframe" / "eval-worktrees"))
UNAVAILABLE = "unavailable"
GIT_ID = ["-c", "user.name=evaluate", "-c", "user.email=evaluate@localhost"]


def git(*args: str, cwd: Path = config.REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def load_task(task_id: str) -> tuple[Path, dict]:
    folder = next(TASKS.glob(f"{task_id}*"))
    return folder, json.loads((folder / "task.json").read_text())


def variants() -> dict:
    return json.loads(VARIANTS.read_text())


def tree_hash(root: Path, patterns: list[str]) -> str:
    """sha256 over the named files (relative path + content), so agent and skill versions are comparable."""
    h = hashlib.sha256()
    for f in sorted(p for pat in patterns for p in root.glob(pat) if p.is_file()):
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:16]


def fill(args: list[str], folder: Path, **values: str) -> list[str]:
    """Substitute {task} (the task folder) and any other named values in command arguments."""
    return [a.format(task=folder, **values) for a in args]


def timed(cmd: list[str], cwd: Path, stdin: str | None = None, timeout: float | None = None) -> dict:
    start = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out, err = "timeout", e.stdout or "", e.stderr or ""
    return {"cmd": cmd, "rc": rc, "seconds": round(time.perf_counter() - start, 3), "stdout": out, "stderr": err}


def prepare(run_dir: Path, base: str, folder: Path, task: dict) -> tuple[Path, str]:
    """Worktree at `base`, task setup applied and committed: returns (worktree, start commit)."""
    tree = WORKTREES / run_dir.name
    git("worktree", "add", "--detach", str(tree), base)
    if task.get("setup"):
        r = timed(fill(task["setup"], folder), tree)
        (run_dir / "setup.log").write_text(r["stdout"] + r["stderr"])
        if r["rc"] != 0:
            raise RuntimeError(f"task setup failed rc={r['rc']}, see {run_dir / 'setup.log'}")
    git("add", "-A", cwd=tree)
    git(*GIT_ID, "commit", "-q", "--allow-empty", "-m", f"eval task start {task['id']} v{task['version']}", cwd=tree)
    return tree, git("rev-parse", "HEAD", cwd=tree)


def claude_metrics(stdout: str) -> dict:
    """Metrics from `claude -p --output-format json`; anything absent is 'unavailable'."""
    try:
        r = json.loads(stdout)
    except json.JSONDecodeError:
        r = {}
    usage = r.get("usage") or {}
    tokens = {k: usage.get(k, UNAVAILABLE) for k in
              ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")}
    return {"session_id": r.get("session_id", UNAVAILABLE), "is_error": r.get("is_error", UNAVAILABLE),
            "num_turns": r.get("num_turns", UNAVAILABLE), "duration_ms": r.get("duration_ms", UNAVAILABLE),
            "duration_api_ms": r.get("duration_api_ms", UNAVAILABLE), "tokens": tokens,
            "models": sorted((r.get("modelUsage") or {}).keys()) or UNAVAILABLE,
            "estimated_cost_usd": r.get("total_cost_usd", UNAVAILABLE), "actual_cost_usd": UNAVAILABLE}


def check_answer(tree: Path, rules: dict) -> dict:
    """Explanation tasks: the answer file must exist, contain every required phrase and cite required files."""
    path = tree / rules["file"]
    text = path.read_text() if path.exists() else ""
    missing = [p for p in rules.get("must_include", []) if not re.search(p, text, re.I)]
    uncited = [c for c in rules.get("must_cite", []) if not re.search(re.escape(c) + r":\d+", text)]
    return {"name": "answer", "passed": bool(text) and not missing and not uncited,
            "missing": missing, "uncited": uncited}


def run_checks(tree: Path, folder: Path, task: dict, run_dir: Path) -> list[dict]:
    results = []
    for c in task.get("checks", []):
        r = timed(fill(c["cmd"], folder), tree, timeout=c.get("timeout", 1800))
        (run_dir / f"check-{c['name']}.log").write_text(r["stdout"] + r["stderr"])
        m = re.search(r"(\d+)/(\d+) cases pass", r["stdout"])
        results.append({"name": c["name"], "kind": c.get("kind", "functional"), "passed": r["rc"] == 0,
                        "rc": r["rc"], "seconds": r["seconds"],
                        "cases": [int(m.group(1)), int(m.group(2))] if m else None})
    if task.get("answer"):
        results.append(check_answer(tree, task["answer"]) | {"kind": "functional"})
    return results


def changed_files(tree: Path, start: str) -> list[str]:
    git("add", "-A", cwd=tree)
    names = git("diff", "--cached", "--name-only", start, cwd=tree)
    return [n for n in names.splitlines() if n and not n.startswith("results/")]


def run(task_id: str, variant_name: str, model: str, base: str = "HEAD", keep: bool = False) -> Path:
    folder, task = load_task(task_id)
    variant = variants()[variant_name]
    kind = variant.get("kind", "claude")
    base = git("rev-parse", base)
    run_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{task['id']}-{variant_name}-{uuid.uuid4().hex[:6]}"
    run_dir = OUT / run_id
    run_dir.mkdir(parents=True)
    mvs = lock.mainframe_lock(timeout=7200, path=config.EXPERIMENT_LOCK) if task.get("mvs") else nullcontext()
    with mvs:
        tree, start = prepare(run_dir, base, folder, task)
        try:
            prompt = (folder / task["prompt"]).read_text()
            command = fill(variant["command"], folder, model=model, prompt=prompt)
            agent = timed(command, tree, timeout=task.get("agent_timeout", 3600))
            (run_dir / "agent.stdout").write_text(agent["stdout"])
            (run_dir / "agent.stderr").write_text(agent["stderr"])
            checks = run_checks(tree, folder, task, run_dir)
            files = changed_files(tree, start)
            (run_dir / "diff.patch").write_text(git("diff", "--cached", start, "--", ".", ":!results", cwd=tree))
            qa = tree / "EVAL-QA.md"
            record = {
                "run_id": run_id, "task": {"id": task["id"], "version": task["version"], "title": task["title"],
                         "files_sha256": tree_hash(folder, ["*"])},
                "variant": variant_name, "variant_definition": variant, "model_requested": model,
                "agent_kind": kind,
                "repository": {"base_commit": base, "start_commit": start},
                "input_context": {"prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                                  "claude_md": tree_hash(tree, ["CLAUDE.md", ".claude/rules/*.md"]),
                                  "agents": tree_hash(tree, [".claude/agents/*.md"]),
                                  "skills": tree_hash(tree, [".claude/skills/**/*"])},
                "environment": {"claude_code": timed(["claude", "--version"], tree)["stdout"].strip() or UNAVAILABLE,
                                "platform": os.uname().sysname + " " + os.uname().machine, "mvs": bool(task.get("mvs"))},
                "agent": {"rc": agent["rc"], "seconds": agent["seconds"]}
                         | (claude_metrics(agent["stdout"]) if kind == "claude" else {}),
                "checks": checks,
                "functional_pass": all(c["passed"] for c in checks if c["kind"] == "functional"),
                "regressions": [c["name"] for c in checks if c["kind"] == "regression" and not c["passed"]],
                "check_seconds": round(sum(c.get("seconds", 0) for c in checks), 3),
                "files_changed": files, "retries": 0, "human_interventions": 0,
                "qa_report": qa.read_text() if qa.exists() else None,
            }
        finally:
            if t := task.get("teardown"):  # e.g. rebuild the shared MVS load library from the main checkout
                r = timed(fill(t["cmd"], folder), config.REPO if t.get("cwd") == "repo" else tree)
                (run_dir / "teardown.log").write_text(r["stdout"] + r["stderr"])
            if (tree / "results").is_dir():  # evidence written in the worktree (MVS job output, banktest runs)
                shutil.copytree(tree / "results", run_dir / "worktree-results")
            if not keep:
                git("worktree", "remove", "--force", str(tree))
    (run_dir / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return run_dir
