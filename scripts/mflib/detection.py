"""The task to find a planted fault: one folder per program, clean or changed, told apart only by a private key. No model is called here."""
import secrets
import shutil
import tempfile
from pathlib import Path

from . import config, mutants

REQUIREMENTS = "docs/banking/REQUIREMENTS.md"
PROMPT = config.REPO / "evaluation/blind/mutation/prompt.md"
FIELDS = {"file": str, "line": int, "rule": str, "behaviour": str, "evidence": str, "confidence": str}
NEAR = 3


def prepare(recipes: list[dict], commit: str, target: Path) -> dict:
    """Folders in `target`, in random order; returns the key: name -> what is planted there."""
    key = {}
    for recipe in sorted((r for r in recipes if r["kind"] in ("control", "fault")), key=lambda _: secrets.randbits(32)):
        name = f"P{secrets.token_hex(3)}"
        with tempfile.TemporaryDirectory(prefix="mutant-") as tmp:
            tree = Path(tmp) / "tree"
            mutants.copy(tree, commit)
            line = mutants.plant(tree, recipe)
            shutil.copytree(tree / mutants.SOURCE, target / name / "program", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(tree / REQUIREMENTS, target / name)
        key[name] = {"id": recipe["id"], "kind": recipe["kind"], "file": f"program/{Path(recipe['file']).name}" if line else None, "line": line}
    return key


def problems(answer: dict) -> list[str]:
    if not isinstance(answer, dict) or not isinstance(answer.get("defects"), list):
        return ["no list of defects"]
    return [f"defect {i}: {f} is missing or of the wrong kind" for i, d in enumerate(answer["defects"], 1) for f, kind in FIELDS.items() if not isinstance(d, dict) or type(d.get(f)) is not kind]


def grade(answer: dict, planted: dict) -> dict:
    """Finds the place, not the meaning: whether the behaviour is described rightly, and whether other findings are real, is for a reader."""
    if bad := problems(answer):
        return {"valid": False, "problems": bad}
    hits = [d for d in answer["defects"] if planted["line"] and d["file"] == planted["file"] and abs(d["line"] - planted["line"]) <= NEAR]
    return {"valid": True, "located": bool(hits) if planted["line"] else None, "confidence": [d["confidence"] for d in hits], "others_to_judge": len(answer["defects"]) - len(hits),
            "clean_program_flagged": bool(answer["defects"]) if planted["kind"] == "control" else None}

