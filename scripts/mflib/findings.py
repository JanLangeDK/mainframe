"""The answer of a discovery session: one JSON object in the form of evaluation/blind/discovery/prompt.md. Checks its form and its citations, not its truth."""
import json
import re
from pathlib import Path

RULE = {"id": str, "title": str, "effect": str, "condition": str, "action": str, "fields": dict, "exceptions": list, "side_effects": list, "depends_on": list, "sources": list,
        "certainty": str, "intended": str}
QUESTION = {"text": str, "sources": list}
MOST_LINES = 60


def parse(answer: str) -> dict:
    """The object, also when the model put a fence around it."""
    return json.loads(answer[answer.index("{"):answer.rindex("}") + 1])


def form(item: dict, wanted: dict, name: str) -> list[str]:
    if not isinstance(item, dict):
        return [f"{name}: no object"]
    return [f"{name}: {k} is missing or of the wrong kind" for k, kind in wanted.items() if not isinstance(item.get(k), kind)] + [f"{name}: unknown field {k}" for k in item.keys() - wanted.keys()]


def citation(source: dict, folder: Path) -> str:
    """Why the citation is wrong, or nothing."""
    file, first, last = (source.get(k) for k in ("file", "from", "to")) if isinstance(source, dict) else (None, None, None)
    if not isinstance(file, str) or type(first) is not int or type(last) is not int:
        return f"unreadable: {source}"
    path = folder / file
    if ".." in Path(file).parts or Path(file).is_absolute() or not path.is_file():
        return f"no such file: {file}"
    lines = path.read_text().splitlines()
    if not 1 <= first <= last <= len(lines) or last - first >= MOST_LINES:
        return f"no such lines: {file}:{first}-{last}"
    if not any(re.search(r"\w", re.sub(r"^(?:.{6}\*|//\*|\*)$", "", line)) for line in lines[first - 1:last]):
        return f"only empty lines: {file}:{first}-{last}"
    return ""


def problems(found: dict, folder: Path) -> list[str]:
    if not isinstance(found, dict) or not isinstance(found.get("rules"), list) or not isinstance(found.get("questions"), list):
        return ["rules or questions are missing"]
    if not found["rules"]:
        return ["no rule at all"]
    bad, ids = [], [r.get("id") for r in found["rules"] if isinstance(r, dict)]
    for i, rule in enumerate(found["rules"], 1):
        name = f"rule {i}"
        wrong = form(rule, RULE, name)
        bad += wrong
        if wrong:
            continue
        if rule["effect"] not in ("applies", "does not apply") or rule["certainty"] not in ("high", "medium", "low"):
            bad.append(f"{name}: effect or certainty has another value")
        if missing := [d for d in rule["depends_on"] if d not in ids]:
            bad.append(f"{name}: depends on unknown {missing}")
        if not rule["sources"]:
            bad.append(f"{name}: no source")
    for i, question in enumerate(found["questions"], 1):
        bad += form(question, QUESTION, f"question {i}")
    if len(ids) != len(set(ids)):
        bad.append("an id is used twice")
    cited = [(f"{kind} {i}", s) for kind in ("rule", "question") for i, item in enumerate(found[kind + "s"], 1) if isinstance(item, dict) and isinstance(item.get("sources"), list) for s in item["sources"]]
    return bad + [f"{name}: {why}" for name, s in cited if (why := citation(s, folder))]


def unread(found: dict, read: set[str]) -> list[str]:
    """Citations of files that the session never opened."""
    return [f"cited without reading: {s['file']}" for item in found["rules"] + found["questions"] for s in item["sources"] if s["file"] not in read]


def counts(found: dict) -> dict:
    rules = found["rules"]
    return {"rules": len(rules), "applies": sum(r["effect"] == "applies" for r in rules), "does not apply": sum(r["effect"] == "does not apply" for r in rules),
            **{f"certainty {c}": sum(r["certainty"] == c for r in rules) for c in ("high", "medium", "low")}, "questions": len(found["questions"]),
            "citations": sum(len(x["sources"]) for x in rules + found["questions"])}
