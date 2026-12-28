"""Compare the COBOL program on MVS with its modern implementation.

Usage: uv run scripts/compare.py [SUITE] [--volume N] [--timeout SECS]
  - every case: modern output vs expected.txt, and vs the latest MVS regression output for that case
  - --volume N: deterministic N-record synthetic file, run on MVS and locally, diff the two reports
Writes results/compare/<timestamp>.json. Exit: 0 all equivalent | 2 any difference | 3 timeout | 4 unreachable
"""
import argparse
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

from mflib import cobol, config, jobs, lock, report

CPU = re.compile(r"IEF374I STEP /(\S+)\s*/ STOP .*?CPU\s+(\d+)MIN (\d+\.\d+)SEC")


def modern(suite: dict, data: Path) -> tuple[list[str], float]:
    t = time.perf_counter()
    out = subprocess.run(["uv", "run", "-q", str(config.REPO / suite["modern"]), str(data)],
                         capture_output=True, text=True, check=True).stdout
    return out.splitlines(), time.perf_counter() - t


def mvs_report(suite: dict, case: str) -> list[str] | None:
    runs = sorted(config.RESULTS.glob("regression/*.json"))
    for summary in reversed(runs):
        for r in json.loads(summary.read_text()):
            if r["case"] == case and r["status"] == "PASS":
                return report.extract(Path(r["evidence"]).read_text(), suite["begin"], suite["end"])
    return None


def volume_data(n: int) -> str:
    rnd = random.Random(42)
    rows = []
    for i in range(n):
        salary = "ABCDEFGHI" if i % 97 == 0 else f"{rnd.randint(1, 9_999_999):09d}"
        rows.append(f"{500000 + i:06d}{f'SYNTH EMPLOYEE {i:05d}':<20}{salary}".ljust(80))
    return "\n".join(rows) + "\n"


def volume(suite: dict, n: int, timeout: float) -> dict:
    data = config.RESULTS / "compare" / f"volume-{n}.dat"
    data.write_text(volume_data(n))
    src = (config.REPO / suite["source"]).read_text()
    jcl = cobol.build_jcl("RVOLUME", src, cobol.load_copybooks(src, config.REPO / "copybooks"),
                          inputs={dd: data.read_text() for dd in suite["inputs"]}, outputs=suite["outputs"])
    t = time.perf_counter()
    run = jobs.submit_and_wait(jcl, timeout)
    elapsed = time.perf_counter() - t
    if run is None:
        return {"case": f"volume-{n}", "status": "TIMEOUT"}
    cobol_out = report.extract(run.job.text, suite["begin"], suite["end"]) or []
    modern_out, modern_s = modern(suite, data)
    cpu = {s: int(m) * 60 + float(sec) for s, m, sec in CPU.findall(run.job.text)}
    d = report.diff(cobol_out, modern_out)
    return {"case": f"volume-{n}", "status": "EQUIVALENT" if run.result.ok() and not d else "DIFFERENT",
            "records": n, "report_lines": len(cobol_out), "mvs_job_wallclock_s": round(elapsed, 2),
            "mvs_go_step_cpu_s": cpu.get("GO"), "modern_wallclock_s": round(modern_s, 3),
            "diff": d[:40], "evidence": str(run.output)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("suite", nargs="?", default="payroll")
    ap.add_argument("--volume", type=int)
    ap.add_argument("--timeout", type=float, default=900)
    a = ap.parse_args()
    base = config.REPO / "tests/cases" / a.suite
    suite = json.loads((base / "case.json").read_text())
    (config.RESULTS / "compare").mkdir(parents=True, exist_ok=True)
    results = []
    for case in sorted(p for p in base.iterdir() if p.is_dir()):
        out, secs = modern(suite, case / "input.dat")
        expected = (case / "expected.txt").read_text().splitlines()
        mvs = mvs_report(suite, case.name)
        same = out == expected and mvs == out
        results.append({"case": case.name, "status": "EQUIVALENT" if same else "DIFFERENT",
                        "modern_vs_expected": report.diff(expected, out),
                        "modern_vs_mvs": report.diff(mvs, out) if mvs else "no passing MVS run found",
                        "modern_wallclock_s": round(secs, 3)})
    try:
        if a.volume:
            results.append(volume(suite, a.volume, a.timeout))
    except (OSError, lock.LockTimeout) as e:
        print(f"mainframe unreachable: {e}", file=sys.stderr)
        return jobs.INFRA
    for r in results:
        extra = {k: v for k, v in r.items() if k.endswith("_s") or k in ("records", "report_lines")}
        print(f"{r['status']:<11} {r['case']:<12} {extra}")
    out = config.RESULTS / "compare" / f"{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"summary: {out}")
    if any(r["status"] == "TIMEOUT" for r in results):
        return jobs.TIMEOUT
    return jobs.OK if all(r["status"] == "EQUIVALENT" for r in results) else jobs.FAILED


if __name__ == "__main__":
    sys.exit(main())
