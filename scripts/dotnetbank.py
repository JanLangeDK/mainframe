"""The .NET online bank (modernization/online) as an implementation of the workflow cases: scripts/equivalence.py --impl dotnet.
No web page, no MVS: Bank.Driver plays the steps on the application's use cases, with data in a temporary folder."""
import json
import subprocess
import tempfile
from pathlib import Path

from mflib import config

ONLINE = config.REPO / "modernization" / "online"
ARTIFACTS = ONLINE / "artifacts"  # apart from the batch version's own compiler output, so that both may be built at once


def build() -> None:
    """One process (-m:1): several would talk over sockets, which the confined QA run forbids."""
    done = subprocess.run(["dotnet", "build", str(ONLINE / "Online.slnx"), "-c", "Release", "--artifacts-path", str(ARTIFACTS), "-m:1", "-v", "q", "--nologo"],
                          capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"the .NET bank does not compile:\n{done.stdout}{done.stderr}")


def program(project: str, name: str) -> list[str]:
    folder = ARTIFACTS / "bin" / project / "release"
    return ["dotnet", str(folder / f"{name}.dll")]


def seed(project: str) -> str:
    return str(ARTIFACTS / "bin" / project / "release" / "seed")


class DotnetBank:
    def __init__(self) -> None:
        build()
        self.driver = None

    def reset(self, folder: Path | None = None) -> None:
        """A new bank in `folder`, normally a temporary one."""
        self.temporary = None if folder else tempfile.TemporaryDirectory(prefix="bank-")
        self.data = folder or Path(self.temporary.name)
        self.driver = subprocess.Popen([*program("Driver", "Bank.Driver"), str(self.data), seed("Driver")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def perform(self, step: dict) -> dict:
        self.driver.stdin.write(json.dumps(step) + "\n")
        self.driver.stdin.flush()
        answer = self.driver.stdout.readline()
        if not answer:
            raise RuntimeError(f"the .NET bank ended at {step}")
        return json.loads(answer)

    def close(self) -> None:
        if self.driver:
            self.driver.communicate()  # end of input ends the program
            if self.temporary:
                self.temporary.cleanup()
            self.driver = None
