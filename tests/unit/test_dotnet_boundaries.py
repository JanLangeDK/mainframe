"""The .NET online bank keeps its layers apart: rules in the batch library, use cases in App, the web only on top, and no way to MVS."""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ONLINE = REPO / "modernization" / "online"
SEMANTIC = REPO / "modernization" / "banking" / "csharp" / "semantic"


def code(folder: Path) -> str:
    return "\n".join(p.read_text() for p in sorted(folder.glob("**/*.cs")) if not {"bin", "obj"} & set(p.relative_to(folder).parts))


def references(project: Path) -> list[str]:
    return [Path(r).stem for r in re.findall(r'<ProjectReference Include="([^"]+)"', project.read_text())]


class BoundariesTest(unittest.TestCase):
    def test_each_layer_knows_only_the_one_below(self):
        self.assertEqual(references(SEMANTIC / "Bank.csproj"), [])
        self.assertEqual(references(ONLINE / "App/App.csproj"), ["Bank"])
        self.assertEqual(references(ONLINE / "Web/Web.csproj"), ["App"])
        for program in ("Driver", "Operator"):
            self.assertEqual(references(ONLINE / f"{program}/{program}.csproj"), ["App"])

    def test_no_packages(self):
        for project in [SEMANTIC / "Bank.csproj", *ONLINE.glob("*/*.csproj")]:
            self.assertNotIn("PackageReference", project.read_text(), project)

    def test_rules_and_use_cases_do_not_know_the_web(self):
        for folder in (SEMANTIC, ONLINE / "App"):
            self.assertNotRegex(code(folder), r"AspNetCore|HttpContext|WebApplication")
            self.assertIn('Sdk="Microsoft.NET.Sdk"', next(folder.glob("*.csproj")).read_text())

    def test_no_connection_to_the_mainframe(self):
        for folder in (SEMANTIC, ONLINE / "App", ONLINE / "Web", ONLINE / "Operator"):
            self.assertNotRegex(code(folder), r"System\.Net|Socket|HttpClient|Process\.|3270|3505|HERC0|tk5")

    def test_test_stops_exist_only_in_the_test_program(self):
        for folder in (SEMANTIC, ONLINE / "App", ONLINE / "Web", ONLINE / "Operator"):
            self.assertNotRegex(code(folder), r"PlannedStop|BreakableStore")

    def test_only_one_place_calculates(self):
        """Fees, interest, reasons and posting are in the batch library; the application never changes a balance."""
        self.assertNotRegex(code(ONLINE), r"Balance\s*[-+]?=[^=>]|OverdraftFee|DailyAccrual|CreditRate|new Posting")


if __name__ == "__main__":
    unittest.main()
