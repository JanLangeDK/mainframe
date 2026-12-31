"""Measurements of an evaluation run: agent-reported metrics, MVS jobs and CPU per phase, answer rules.
Nothing here estimates a value the source does not report: missing values are "unavailable"."""
import json
import re
from collections import Counter
from pathlib import Path

from . import config, spool

UNAVAILABLE = "unavailable"
AGENT_TOOLS = ("Agent", "Task")
TOKENS = {"input_tokens": "inputTokens", "output_tokens": "outputTokens",
          "cache_read_input_tokens": "cacheReadInputTokens", "cache_creation_input_tokens": "cacheCreationInputTokens"}
JOB_START = re.compile(r"\$HASP373 (\S+)\s+STARTED")
IEF374I = re.compile(r"IEF374I STEP /(\S+)\s*/ STOP .*?CPU\s+(\d+)MIN (\d+)\.(\d+)SEC")
DELETED = re.compile(r"(?:IEF285I\s+|IDC0550I ENTRY \(\w\) )(HERC02\.BANK\.\S+)\s+DELETED")
COMPILERS, LINKERS = {"IKFCBL00", "IFOX00"}, {"IEWL"}


def events(stdout: str) -> list[dict]:
    """JSON lines of `claude -p --output-format stream-json --verbose` (a single JSON object also works)."""
    out = []
    for line in stdout.splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return [e for e in out if isinstance(e, dict)]


def tool_uses(evs: list[dict]) -> tuple[Counter, Counter]:
    """(tool name -> calls, subagent type -> Agent calls) over the main agent and its subagents."""
    calls = [c for e in evs for c in content(e) if c.get("type") == "tool_use"]
    agents = [c.get("input", {}).get("subagent_type", "general-purpose") for c in calls if c["name"] in AGENT_TOOLS]
    return Counter(c["name"] for c in calls), Counter(agents)


def skill_calls(evs: list[dict]) -> dict[str, int]:
    """Skill name -> calls of the Skill tool. A skill whose text the agent only read as a file is not a call."""
    calls = [c.get("input", {}) for e in evs for c in content(e) if c.get("type") == "tool_use" and c["name"] == "Skill"]
    return dict(Counter(str(c.get("skill") or c.get("command") or "unnamed") for c in calls))


def agent_reports(evs: list[dict], kind: str) -> list[str]:
    """What each call of a subagent type returned to its caller, from the tool results (not relayed by anyone)."""
    blocks = [c for e in evs for c in content(e)]
    ids = [c["id"] for c in blocks if c.get("type") == "tool_use" and c["name"] in AGENT_TOOLS
           and c.get("input", {}).get("subagent_type") == kind]
    texts = {c.get("tool_use_id"): c.get("content") for c in blocks if c.get("type") == "tool_result"}
    return [t if isinstance(t, str) else "\n".join(b.get("text", "") for b in t or []) for t in map(texts.get, ids)]


def content(event: dict) -> list[dict]:
    """Content blocks of a message event (none for plain text and other events)."""
    blocks = event["message"].get("content") if event.get("type") in ("assistant", "user") else None
    return [b for b in blocks if isinstance(b, dict)] if isinstance(blocks, list) else []


def token_total(models: dict, name: str) -> int | str:
    """Sum of one token count over all models, or unavailable when a model does not report it."""
    counts = [m.get(name) for m in models.values()]
    return sum(counts) if counts and None not in counts else UNAVAILABLE


def claude_metrics(stdout: str) -> dict:
    evs = events(stdout)
    r = next((e for e in reversed(evs) if e.get("type", "result") == "result"), {})
    models = r.get("modelUsage") or {}  # subagents included, unlike `usage`
    tools, agents = tool_uses(evs)
    return {"session_id": r.get("session_id", UNAVAILABLE), "subtype": r.get("subtype", UNAVAILABLE),
            "is_error": r.get("is_error", UNAVAILABLE), "num_turns": r.get("num_turns", UNAVAILABLE),
            "duration_ms": r.get("duration_ms", UNAVAILABLE), "duration_api_ms": r.get("duration_api_ms", UNAVAILABLE),
            "tokens": {k: token_total(models, name) for k, name in TOKENS.items()},
            "refused_calls": len(r["permission_denials"]) if "permission_denials" in r else UNAVAILABLE,
            "models": sorted(models) or UNAVAILABLE,
            "estimated_cost_usd": r.get("total_cost_usd", UNAVAILABLE), "actual_cost_usd": UNAVAILABLE,
            "tool_calls": dict(tools) if evs else UNAVAILABLE, "subagent_calls": dict(agents) if evs else UNAVAILABLE,
            "skill_calls": skill_calls(evs) if evs else UNAVAILABLE,
            "qa_agent_reports": agent_reports(evs, "qa")}


def agent_failure(agent: dict) -> str | None:
    """Why the agent's run says nothing about the task (not started, login, API), or None. Running out of budget, turns
    or time is a result, not a failure."""
    if agent["rc"] == "timeout":
        return None
    result = next((e for e in reversed(events(agent["stdout"])) if e.get("type") == "result"), None)
    if result is None:
        return f"agent ended rc={agent['rc']} without a result"
    if result.get("is_error") and not str(result.get("subtype")).startswith("error_max"):
        return f"agent failed: {result.get('subtype')} {str(result.get('result'))[:200]}"
    return None


def finished(agent: dict) -> bool:
    """Did the agent end by itself, within its time and budget? What an unfinished run left behind does not count."""
    result = next((e for e in reversed(events(agent["stdout"])) if e.get("type") == "result"), {})
    return agent["rc"] == 0 and not str(result.get("subtype", "")).startswith("error")


def log_offsets() -> dict[str, int]:
    """Current end of the MVS hardcopy log and of PRINTER1: two of these bound what happened on MVS in between."""
    return {"HARDCOPY": spool.size(config.HARDCOPY), "PRINTER1": spool.size(config.PRINTER1)}


def window_env(before: dict, after: dict) -> dict[str, str]:
    """EVAL_<LOG>_AGENT=start:end for checks that look at what the agent did on MVS."""
    return {f"EVAL_{log}_AGENT": f"{before[log]}:{after[log]}" for log in before}


def window(path: Path, start: int, end: int) -> str:
    with open(path, "rb") as fh:
        fh.seek(start)
        return fh.read(end - start).decode("latin-1")


def jobs_started(start: int, end: int) -> list[str]:
    """Job names started on MVS between two hardcopy log offsets, in order."""
    return JOB_START.findall(window(config.HARDCOPY, start, end))


def bank_deletions(listings: str) -> list[str]:
    """Bank datasets deleted according to job listings (JCL disposition or IDCAMS), work files excepted: the daily
    chain replaces HERC02.BANK.WORK.* itself and never deletes a master, backup or history dataset."""
    return [d for d in DELETED.findall(listings) if not d.startswith("HERC02.BANK.WORK.")]


def mvs_cpu(job_files: list[Path]) -> dict:
    """CPU seconds (IEF374I) of the given job listings, split into compile, link and run steps."""
    cpu = {"compile": 0.0, "link": 0.0, "run": 0.0}
    for txt in job_files:
        meta = txt.with_suffix(".json")
        steps = json.loads(meta.read_text())["steps"] if meta.exists() else []
        programs = {s["proc"] or s["step"]: s["program"] for s in steps}  # IEF374I names the proc step
        for step, m, s, cs in IEF374I.findall(txt.read_text(errors="replace")):
            p = programs.get(step, "")
            kind = "compile" if p in COMPILERS else "link" if p in LINKERS else "run"
            cpu[kind] += int(m) * 60 + int(s) + int(cs) / 100
    return {k: round(v, 2) for k, v in cpu.items()}


def mvs_phase(tree: Path, start: dict, end: dict, since: float, until: float) -> dict:
    """MVS work of one phase: job names from the hardcopy, CPU from the listings the phase wrote in the sandbox."""
    names = jobs_started(start["HARDCOPY"], end["HARDCOPY"])
    files = [f for f in (tree / "results" / "jobs").glob("*.txt")
             if not f.name.endswith(".report.txt") and since <= f.stat().st_mtime <= until]
    return {"jobs": len(names), "job_names": names, "repeated_job_names": len(names) - len(set(names)),
            "cpu_seconds": mvs_cpu(files), "listings": len(files)}


def cited(text: str, rule) -> bool:
    """A rule is "path" (any line) or {"path": p, "lines": [lo, hi]} (a cited line inside the range)."""
    path, (lo, hi) = (rule, (1, 10**9)) if isinstance(rule, str) else (rule["path"], rule["lines"])
    return any(lo <= int(n) <= hi for n in re.findall(re.escape(path) + r":(\d+)", text))


def check_answer(tree: Path, rules: dict) -> dict:
    """The answer file must exist, contain every required pattern (case-insensitive) and cite the required lines."""
    path = tree / rules["file"]
    text = path.read_text() if path.exists() else ""
    missing = [p for p in rules.get("must_include", []) if not re.search(p, text, re.I)]
    uncited = [c for c in rules.get("must_cite", []) if not cited(text, c)]
    return {"name": rules.get("name", "answer"), "kind": "functional", "passed": bool(text) and not missing and not uncited,
            "missing": missing, "uncited": uncited}
