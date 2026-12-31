"""The task to find a planted fault: one folder per program, clean or changed, told apart only by a private key. No model is called here."""
import os
import secrets
import shutil
import tempfile
from pathlib import Path

from . import config, mutants

REQUIREMENTS = "docs/banking/REQUIREMENTS.md"
PROMPT = config.REPO / "evaluation/blind/mutation/prompt.md"
FIELDS = {"file": str, "line": int, "rule": str, "behaviour": str, "evidence": str, "confidence": str}
NEAR = 3
DATE = 1_800_000_000
CONFIDENCE = ("high", "medium", "low")


def prepare(recipes: list[dict], commit: str, target: Path) -> dict:
    """Folders in `target`, in random order; returns the key: name -> what is planted there."""
    key = {}
    os.umask(0o077)
    target.mkdir()
    for recipe in sorted((r for r in recipes if r["kind"] in ("control", "fault")), key=lambda _: secrets.randbits(32)):
        name = f"P{secrets.token_hex(3)}"
        with tempfile.TemporaryDirectory(prefix="mutant-") as tmp:
            tree = Path(tmp) / "tree"
            mutants.copy(tree, commit)
            line = mutants.plant(tree, recipe)
            shutil.copytree(tree / mutants.SOURCE, target / name / "program", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(tree / REQUIREMENTS, target / name)
        for path in (target / name, *(target / name).rglob("*")):
            os.utime(path, (DATE, DATE))  # a newer file would be the answer
        key[name] = {"id": recipe["id"], "kind": recipe["kind"], "file": f"program/{Path(recipe['file']).name}" if line else None, "line": line}
    return key


def problems(answer: dict) -> list[str]:
    if not isinstance(answer, dict) or not isinstance(answer.get("defects"), list):
        return ["no list of defects"]
    return [f"defect {i}: {f} is missing or of the wrong kind" for i, d in enumerate(answer["defects"], 1) for f, kind in FIELDS.items() if not isinstance(d, dict) or type(d.get(f)) is not kind or (f == "confidence" and d[f] not in CONFIDENCE)]


def grade(answer: dict, planted: dict) -> dict:
    """Finds the place, not the meaning: whether the behaviour is described rightly, and whether other findings are real, is for a reader."""
    if bad := problems(answer):
        return {"valid": False, "problems": bad}
    hits = [d for d in answer["defects"] if planted["line"] and Path(d["file"]).name == Path(planted["file"]).name and abs(d["line"] - planted["line"]) <= NEAR]
    return {"valid": True, "located": bool(hits) if planted["line"] else None, "explained": None,  # for the reader
            "findings": len(answer["defects"]), "confidence": [d["confidence"] for d in hits], "others_to_judge": len(answer["defects"]) - len(hits),
            "clean_program_flagged": bool(answer["defects"]) if planted["kind"] == "control" else None}

