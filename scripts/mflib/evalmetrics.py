"""Measurements of an evaluation run: agent-reported metrics, MVS jobs and CPU per phase, answer rules.
Nothing here estimates a value the source does not report: missing values are "unavailable"."""
import json
import re
from collections import Counter
from pathlib import Path

from . import config

UNAVAILABLE = "unavailable"
TOKENS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
JOB_START = re.compile(r"\$HASP373 (\S+)\s+STARTED")
IEF374I = re.compile(r"IEF374I STEP /(\S+)\s*/ STOP .*?CPU\s+(\d+)MIN (\d+)\.(\d+)SEC")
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
    tools, agents = Counter(), Counter()
    for e in evs:
        if e.get("type") != "assistant":
            continue
        for c in e.get("message", {}).get("content", []):
            if c.get("type") == "tool_use":
                tools[c["name"]] += 1
                if c["name"] in ("Agent", "Task"):
                    agents[c.get("input", {}).get("subagent_type", "general-purpose")] += 1
    return tools, agents


def claude_metrics(stdout: str) -> dict:
    evs = events(stdout)
    r = next((e for e in reversed(evs) if e.get("type", "result") == "result"), {})
    usage = r.get("usage") or {}
    tools, agents = tool_uses(evs)
    return {"session_id": r.get("session_id", UNAVAILABLE), "subtype": r.get("subtype", UNAVAILABLE),
            "is_error": r.get("is_error", UNAVAILABLE), "num_turns": r.get("num_turns", UNAVAILABLE),
            "duration_ms": r.get("duration_ms", UNAVAILABLE), "duration_api_ms": r.get("duration_api_ms", UNAVAILABLE),
            "tokens": {k: usage.get(k, UNAVAILABLE) for k in TOKENS},
            "models": sorted((r.get("modelUsage") or {}).keys()) or UNAVAILABLE,
            "estimated_cost_usd": r.get("total_cost_usd", UNAVAILABLE), "actual_cost_usd": UNAVAILABLE,
            "tool_calls": dict(tools) if evs else UNAVAILABLE, "subagent_calls": dict(agents) if evs else UNAVAILABLE}


def hardcopy_offset() -> int:
    return config.HARDCOPY.stat().st_size if config.HARDCOPY.exists() else 0


def jobs_started(start: int, end: int) -> list[str]:
    """Job names started on MVS between two hardcopy log offsets, in order."""
    with open(config.HARDCOPY, "rb") as fh:
        fh.seek(start)
        text = fh.read(end - start).decode("latin-1")
    return JOB_START.findall(text)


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


def mvs_phase(tree: Path, start: int, end: int, since: float, until: float) -> dict:
    """MVS work of one phase: job names from the hardcopy, CPU from the listings the phase wrote in the sandbox."""
    names = jobs_started(start, end)
    files = [f for f in (tree / "results" / "jobs").glob("*.txt")
             if not f.name.endswith(".report.txt") and since <= f.stat().st_mtime <= until]
    return {"jobs": len(names), "job_names": names, "resubmissions": len(names) - len(set(names)),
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
