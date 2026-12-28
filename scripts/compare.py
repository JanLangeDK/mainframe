"""Compare the COBOL program on MVS with its modern implementation.

Usage: uv run scripts/compare.py [SUITE] [--volume N] [--timeout SECS]
  - every case: modern output vs expected.txt, and vs the latest MVS regression output for that case
  - --volume N: deterministic N-record synthetic file, run on MVS and locally, diff the two reports
Writes results/compare/<timestamp>.json. Exit: 0 all equivalent | 2 any difference | 3 timeout | 4 unreachable
"""
import argparse
import importlib.util
import json
import random
import re
import resource
import subprocess
import sys
import time
from pathlib import Path

from mflib import cobol, config, jobs, lock, report

# IEFACTRT accounting box: "Stepname: GO ..." / "elapsed time  00:00:00,08" / "CPU time  00:00:00,05"
STEPBOX = re.compile(r"Stepname: (\S+).*\n\*\s+elapsed time\s+(\d+):(\d+):(\d+),(\d+).*\n"
                     r"\*\s+CPU time\s+(\d+):(\d+):(\d+),(\d+)")


def seconds(h: str, m: str, s: str, cs: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(cs) / 100


IEF374I = re.compile(r"IEF374I STEP /(\S+)\s*/ STOP .*?CPU\s+(\d+)MIN (\d+)\.(\d+)SEC")


def mvs_step_times(text: str) -> dict[str, dict[str, float | None]]:
    """Per-step elapsed + CPU from the IEFACTRT box; when the box is not printed, CPU only from IEF374I."""
    times = {s: {"elapsed_s": None, "cpu_s": seconds("0", m, sec, cs)} for s, m, sec, cs in IEF374I.findall(text)}
    times |= {g[0]: {"elapsed_s": seconds(*g[1:5]), "cpu_s": seconds(*g[5:9])} for g in STEPBOX.findall(text)}
    return times


def modern(suite: dict, data: Path) -> tuple[list[str], dict[str, float]]:
    """Run the modern CLI (output for equivalence) and time its core in-process (CPU vs elapsed)."""
    cpu0, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), time.perf_counter()
    out = subprocess.run(["uv", "run", "-q", str(config.REPO / suite["modern"]), str(data)],
                         capture_output=True, text=True, check=True).stdout
    wall, cpu1 = time.perf_counter() - t0, resource.getrusage(resource.RUSAGE_CHILDREN)
    spec = importlib.util.spec_from_file_location("modern", config.REPO / suite["modern"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    records = data.read_text().splitlines()
    c, t = time.process_time(), time.perf_counter()
    mod.report(records)
    return out.splitlines(), {
        "process_elapsed_s": round(wall, 3),
        "process_cpu_s": round(cpu1.ru_utime + cpu1.ru_stime - cpu0.ru_utime - cpu0.ru_stime, 3),
        "compute_elapsed_s": round(time.perf_counter() - t, 4), "compute_cpu_s": round(time.process_time() - c, 4)}


def mvs_report(suite: dict, case: str) -> list[str] | None:
    runs = sorted(config.RESULTS.glob("regression/*.json"))
    for summary in reversed(runs):
        for r in json.loads(summary.read_text()):
            if r["case"] == case and r["status"] == "PASS":
                return report.lines(Path(r["report"]).read_text()) if "report" in r else None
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
    try:
        run = jobs.submit_and_wait(jcl, timeout)
    except jobs.JobTimeout as e:
        return {"case": f"volume-{n}", "status": "TIMEOUT", "error": str(e)}
    elapsed = time.perf_counter() - t
    cobol_out = report.lines(run.job.report or "")
    modern_out, modern_t = modern(suite, data)
    go = mvs_step_times(run.job.text).get("GO", {})
    d = report.diff(cobol_out, modern_out)
    new_warnings = run.result.unexpected_diagnostics(suite.get("allowed_warnings", []))
    ok = run.result.ok() and run.job.report is not None and not d and not new_warnings
    return {"case": f"volume-{n}", "status": "EQUIVALENT" if ok else "DIFFERENT", "new_warnings": new_warnings,
            "records": n, "report_lines": len(cobol_out),
            "mvs_go_step_elapsed_s": go.get("elapsed_s"), "mvs_go_step_cpu_s": go.get("cpu_s"),
            "mvs_job_roundtrip_elapsed_s": round(elapsed, 2),
            **{f"modern_{k}": v for k, v in modern_t.items()}, "diff": d[:40], "evidence": str(run.output)}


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
        out, times = modern(suite, case / "input.dat")
        expected = report.lines((case / "expected.txt").read_text())
        mvs = mvs_report(suite, case.name)
        same = out == expected and mvs == out
        results.append({"case": case.name, "status": "EQUIVALENT" if same else "DIFFERENT",
                        "modern_vs_expected": report.diff(expected, out),
                        "modern_vs_mvs": report.diff(mvs, out) if mvs else "no passing MVS run found",
                        **{f"modern_{k}": v for k, v in times.items()}})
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
