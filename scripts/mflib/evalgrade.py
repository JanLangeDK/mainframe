"""Grading of evaluation runs by a reader who does not know the variant: blind folders, grades checked against evaluation/rubric.json,
and a key that opens only when every run has its grade."""
import hashlib
import json
import random
import re
import secrets
import time
from pathlib import Path

from . import config, evalagent, evalmetrics, evaluate, evaluatorstore, proc

RUBRIC = config.REPO / "evaluation" / "rubric.json"
EVAL = config.RESULTS / "eval"
BLIND = config.REPO.parent / "eval-blind"  # outside the project: a grader started there gets no project notes


def final_report(stdout: str) -> str:
    """The agent's last message to the user."""
    return next((str(e.get("result", "")) for e in reversed(evalmetrics.events(stdout)) if e.get("type") == "result"), "")


def neutral(text: str) -> str:
    """The report without words that tell the variant: helpers, reviewers, skills and models all become "the author"."""
    names = "|".join(re.escape(p.stem) for p in sorted((config.REPO / ".claude/agents").glob("*.md")))
    who = rf"(?:(?:the|an?|our|both|its|my)\s+)?(?:(?:independent|read-only|specialist|separate|second)\s+)*[`*]*\b(?:{names}|QA|(?:sub-?)?agents?|helpers?|implementers?|reviewers?|specialists?|director)\b[`*]*(?:\s+(?:sub-?)?(?:agents?|review|report))?"
    for pattern, word in ((r"\bPASS WITH FINDINGS\b", "good, with remarks"), (r"\bverdict\b", "result"), (r"\bEVAL-QA(?:\.md)?", "a note"), (r"\bclaude[-\w.]*|\b(?:sonnet|opus|haiku|fable)\b(?:[ -]\d[\w.]*)?", "the author"), (who, "the author"),
                          (r"\b(?:the|a|project)?\s*[`/\w-]*\bskills?\b", " the instructions"), (r"\bindependent(?:ly)?\b", ""), (r"\bdelegat\w+", "did"),
                          (r"the author(?:(?:,| and|;| or)\s*the author)+", "the author")):
        text = re.sub(pattern, word, text, flags=re.I)
    return text


def without_file(diff: str, name: str) -> str:
    """The diff without the part about one file."""
    return "".join(part for part in re.split(r"(?m)^(?=diff --git )", diff) if not part.startswith(f"diff --git a/{name} "))


def neutral_documents(diff: str) -> str:
    """The same for the lines a diff adds to documents (.md); code stays as it is."""
    parts = re.split(r"(?m)^(?=diff --git )", diff)
    return "".join(re.sub(r"(?m)^\+(?!\+\+ ).*", lambda m: neutral(m[0]), p) if p.split("\n")[0].endswith(".md") else p for p in parts)


def note(target: Path, text: str) -> None:
    with open(target / "log.txt", "a") as out:
        out.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")


def blind(names: list[str], target: Path = BLIND) -> Path:
    """A new batch: per run a folder with a random name, holding only the task, the diff and the neutral report. Which is which stands in the key, outside this
    repository; the batch keeps its checksum. Results of the automatic checks stay out: they are another measure."""
    records = {name: json.loads((EVAL / name / "run.json").read_text()) for name in names}
    if bad := [name for name, r in records.items() if "error" in r or r.get("agent", {}).get("finished") is False]:
        raise ValueError(f"not finished, so nothing to grade: {', '.join(bad)}")
    target.mkdir(parents=True)
    (target / "runs").mkdir()
    (target / "runs" / "rubric.json").write_bytes(RUBRIC.read_bytes())
    ids = {secrets.token_hex(3): name for name in random.sample(names, len(names))}
    key = target_key(target)
    key.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    key.write_text(json.dumps({"runs": ids, "random": secrets.token_hex(16)}, indent=1) + "\n")
    key.chmod(0o600)
    for id, name in ids.items():
        run, folder = EVAL / name, target / "runs" / id
        folder.mkdir(parents=True)
        (folder / "diff.patch").write_text(neutral_documents(without_file((run / "diff.patch").read_text(), "EVAL-QA.md")))
        (folder / "report.md").write_text(neutral(final_report((run / "agent.stdout").read_text())) + "\n")
        (folder / "task.md").write_text(evaluate.task_text(records[name]["task"]["id"]))
    (target / "batch.json").write_text(json.dumps({"runs": sorted(ids), "key_sha256": digest(key), "rubric_sha256": digest(RUBRIC)}, indent=1) + "\n")
    note(target, f"batch of {len(ids)} runs made, key sealed")
    return target


GRADER = """You grade programming work. This folder holds rubric.json and one folder per piece of work, named by a random id: task.md (what was asked), diff.patch (what was changed) and report.md (what the author said). Read all of them completely.
Grade each piece on its own by rubric.json; the order means nothing. Judge only what the files show. You cannot run anything: an extra finding counts as confirmed only when the diff proves it, with file:line as evidence.
Answer with one JSON object and nothing else: {"<id>": {"rubric_version": <number>, "scores": {"<criterion>": 0|1|2, ...}, "reasons": {"<criterion>": "<one sentence>", ...}, "extra_findings": [{"claim": "...", "confirmed": true|false, "evidence": "file:line"}], "recognised": null or "<what told you something about helpers, skills or the model>"}, ...}"""


def read_batch(target: Path, model: str, budget: str) -> dict:
    """A paid session grades the whole batch; its answer is kept and every grade in it is recorded. Returns what the session cost and did.
    Once per batch: a second session would cost again and replace the first answer."""
    if used := [n for n in ("grader.stdout", "grades", "opened") if (target / n).exists()]:
        raise ValueError(f"this batch was graded already, or grading was started: {', '.join(used)}")
    folder = target / "runs"
    env = evalagent.base_env(config.REPO) | {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    answer = proc.timed(evalagent.grader(model, folder, GRADER, budget), folder, env, timeout=evalagent.AGENT_SECONDS)
    (target / "grader.stdout").write_text(answer["stdout"])
    (target / "grader.stderr").write_text(answer["stderr"])
    measured = {"rc": answer["rc"], "seconds": answer["seconds"], "budget_usd": budget} | evalmetrics.claude_metrics(answer["stdout"])
    (target / "grader.json").write_text(json.dumps(measured, indent=1) + "\n")
    if not evalmetrics.finished(answer):
        raise ValueError(f"the grader did not finish: see {target / 'grader.json'}")
    text = final_report(answer["stdout"])
    for id, grade in json.loads(text[text.index("{"):text.rindex("}") + 1]).items():
        record(target, id, grade)
    if missing := [i for i in json.loads((target / "batch.json").read_text())["runs"] if not (target / "grades" / f"{i}.json").exists()]:
        raise ValueError(f"the grader left out {', '.join(missing)}")
    return measured


def digest(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


def target_key(target: Path) -> Path:
    return evaluatorstore.PRIVATE / "runs" / f"eval-key-{target.name}.json"


def problems(grade: dict, rubric: dict) -> list[str]:
    """What is wrong with a grade; empty when it can be recorded."""
    scores = grade.get("scores", {})
    found = [f"rubric_version is not {rubric['version']}"] if grade.get("rubric_version") != rubric["version"] else []
    found += [f"{name}: no score 0, 1 or 2" for name in rubric["criteria"] if scores.get(name) not in (0, 1, 2)]
    found += [f"{name}: not in the rubric" for name in scores if name not in rubric["criteria"]]
    return found + [f"extra finding without evidence: {f.get('claim')}" for f in grade.get("extra_findings", []) if f.get("confirmed") and not f.get("evidence")]


def record(target: Path, id: str, grade: dict) -> dict:
    """Stores the grade of one blind folder, once, before anybody opens the key. A grader who recognised something says so; it is logged."""
    batch, rubric = json.loads((target / "batch.json").read_text()), json.loads(RUBRIC.read_text())
    found = problems(grade, rubric)
    found += [f"{id} is not in this batch"] if id not in batch["runs"] else []
    found += ["the rubric changed after the batch was made"] if digest(RUBRIC) != batch["rubric_sha256"] else []
    found += ["the key was opened already"] if (target / "opened").exists() else []
    found += ["recognised: say null, or what told you something about helpers, skills or the model"] if "recognised" not in grade else []
    if found:
        raise ValueError("; ".join(found))
    (target / "grades").mkdir(exist_ok=True)
    with open(target / "grades" / f"{id}.json", "x") as out:
        json.dump(grade, out, indent=1)
    note(target, f"{id} graded" + (f", NOT BLIND: {grade['recognised']}" if grade["recognised"] else ""))
    return grade


def unblind(target: Path) -> dict[str, str]:
    """Opens the key when every run of the batch has its grade, and puts each grade beside its run."""
    batch, key = json.loads((target / "batch.json").read_text()), target_key(target)
    if missing := [i for i in batch["runs"] if not (target / "grades" / f"{i}.json").exists()]:
        raise ValueError(f"not graded yet: {', '.join(missing)}")
    if digest(key) != batch["key_sha256"]:
        raise ValueError("the key is not the one that was sealed")
    runs = json.loads(key.read_text())["runs"]
    if again := [name for name in runs.values() if (EVAL / name / "grade.json").exists()]:
        raise ValueError(f"has a grade already: {', '.join(again)}")
    (target / "opened").touch(exist_ok=False)
    for id, name in runs.items():
        grade = json.loads((target / "grades" / f"{id}.json").read_text()) | {"blind_id": id, "batch": target.name}
        (EVAL / name / "grade.json").write_text(json.dumps(grade, indent=1) + "\n")
    note(target, "key opened")
    return runs


def summary(name: str) -> str:
    """'8/10 +2' = points of the rubric and confirmed extra findings, 'not blind' when the grader recognised something; '-' when nobody graded the run."""
    path = EVAL / name / "grade.json"
    if not path.exists():
        return "-"
    grade = json.loads(path.read_text())
    return f"{sum(grade['scores'].values())}/{2 * len(grade['scores'])} +{sum(bool(f.get('confirmed')) for f in grade.get('extra_findings', []))}" + (" not blind" if grade.get("recognised") else "")
