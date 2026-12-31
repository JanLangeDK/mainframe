"""Folders with exactly what one role may see (improvement plan 28; evaluation/blind/roles/README.md)."""
import hashlib
import json
from pathlib import Path

from . import config, legacyexport

HOME = config.REPO / "evaluation/blind/roles"
LIST = "MANIFEST.json"


def manifest() -> dict:
    return json.loads((HOME / "roles.json").read_text())


def cited(discovery: dict) -> list[str]:
    return sorted({s["file"] for item in discovery["rules"] + discovery["questions"] for s in item["sources"]})


def contents(role: str, source: dict[str, bytes]) -> dict[str, bytes]:
    """Name in the folder -> content. `source`: the export without comments; only the files that the discovery cites are given."""
    wanted = manifest()["roles"][role]
    files = {Path(f).name: (config.REPO / f).read_bytes() for f in wanted["files"]}
    if wanted["source"]:
        discovery = json.loads((HOME / manifest()["slice"] / "discovery.json").read_text())
        files |= {name: source[name] for name in cited(discovery)}
    return files


def approved_text(contract: dict) -> str:
    """Checksum of what the owner approves: the obligations and the decisions with their answers."""
    text = [[o["id"], o["text"]] for o in contract["obligations"]] + [[d["id"], d["question"], d.get("answer")] for d in contract["decisions"]]
    return hashlib.sha256(json.dumps(text).encode()).hexdigest()


def undecided(contract: dict) -> list[str]:
    """Why nobody may build or test from this contract yet."""
    return ([] if contract["status"].startswith("approved") and contract.get("approved_sha256") == approved_text(contract) else ["this text is not approved"]) + [
        f"{d['id']} has no answer" for d in contract["decisions"] if not d.get("answer")]


def make(role: str, folder: Path, source: dict[str, bytes]) -> dict:
    """Writes the folder with a list of its files and their checksums."""
    folder.mkdir()
    files = contents(role, source)
    for name, content in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)
    listed = {"role": role, "task": manifest()["roles"][role]["task"], "sha256": {n: hashlib.sha256(c).hexdigest() for n, c in sorted(files.items())}}
    (folder / LIST).write_text(json.dumps(listed, indent=1) + "\n")
    return listed


def problems(role: str, folder: Path, source: dict[str, bytes]) -> list[str]:
    """What the folder has too much, too little or changed, compared with what the role may see now."""
    want = {n: hashlib.sha256(c).hexdigest() for n, c in contents(role, source).items()}
    have = {str(p.relative_to(folder)): p for p in folder.rglob("*") if p.is_symlink() or not p.is_dir()}
    listed = have.pop(LIST, None)
    right = json.dumps({"role": role, "task": manifest()["roles"][role]["task"], "sha256": dict(sorted(want.items()))}, indent=1) + "\n"
    if listed is None or listed.is_symlink() or listed.read_bytes() != right.encode():
        return [f"{LIST} is not the list of this role"]
    return ([f"too much: {n}" for n in sorted(have.keys() - want.keys())] + [f"missing: {n}" for n in sorted(want.keys() - have.keys())]
            + [f"link: {n}" for n, p in have.items() if p.is_symlink() or p.stat().st_nlink > 1]
            + [f"changed: {n}" for n in sorted(want.keys() & have.keys()) if have[n].is_file() and hashlib.sha256(have[n].read_bytes()).hexdigest() != want[n]])
