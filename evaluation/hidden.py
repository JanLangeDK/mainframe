"""Hidden cases of the .NET tasks: puts the task's Check program beside the agent's application, builds it and runs it, then the task's page cases if it has any.

Usage (in the check tree): python hidden.py TASK_FOLDER
Prints one line per case and 'n/m cases pass'. A program that does not compile passes none. Exit: 0 all pass | 2 otherwise
"""
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ONLINE = Path("modernization/online")


def compiled(project: str) -> str:
    """Builds one project and what it needs; returns the compiler's errors, empty when it succeeded."""
    done = subprocess.run(["dotnet", "build", str(ONLINE / project), "-c", "Release", "--artifacts-path", str(ONLINE / "artifacts"), "-m:1", "-v", "q", "--nologo"], capture_output=True, text=True)
    return "" if done.returncode == 0 else done.stdout + done.stderr


def page_cases(task: Path) -> dict[str, bool]:
    if not (task / "pages.py").exists():
        return {}
    sys.path.insert(0, "scripts")
    spec = importlib.util.spec_from_file_location("pages", task / "pages.py")
    pages = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pages)
    with tempfile.TemporaryDirectory(prefix="bank-") as folder:
        try:
            return pages.cases(Path(folder)) if not compiled("Online.slnx") else dict.fromkeys(pages.NAMES, False)
        except Exception as e:  # a page that breaks fails its cases, not the grading
            print(f"pages: {e!r}")
            return dict.fromkeys(pages.NAMES, False)


def program_cases(task: Path) -> dict[str, bool]:
    names = re.findall(r'Case\("([^"]+)"', (task / "Check/Program.cs").read_text())
    shutil.copytree(task / "Check", ONLINE / "Check")
    if errors := compiled("Check/Check.csproj"):
        print(errors)
        return dict.fromkeys(names, False)
    with tempfile.TemporaryDirectory(prefix="bank-") as folder:
        try:
            done = subprocess.run(["dotnet", str(ONLINE / "artifacts/bin/Check/release/Check.dll"), folder, str(task)], capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            print("the cases did not end in two minutes")
            return dict.fromkeys(names, False)
    print(done.stdout + done.stderr)
    return {name: f"PASS {name}" in done.stdout.splitlines() for name in names}


def main() -> int:
    task = Path(sys.argv[1]).resolve()
    found = program_cases(task) | page_cases(task)
    print(*(f"{'PASS' if ok else 'FAIL'} {name}" for name, ok in found.items()), sep="\n")
    print(f"{sum(found.values())}/{len(found)} cases pass")
    return 0 if all(found.values()) else 2


if __name__ == "__main__":
    sys.exit(main())
