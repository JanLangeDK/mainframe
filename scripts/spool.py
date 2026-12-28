"""Browse collected job output.

Usage: uv run scripts/spool.py list [-n 20]            saved jobs in results/jobs (newest first)
       uv run scripts/spool.py show JOBNAME [--number N] saved output (latest, or JES2 job N)
       uv run scripts/spool.py summary JOBNAME           parsed steps / diagnostics of latest run
       uv run scripts/spool.py printer JOBNAME           search the live PRINTER1 file (read-only)
Exit:  0 found | 2 not found
"""
import argparse
import json
import sys

from mflib import config, jobs, spool


def saved(name: str, number: int | None = None):
    pattern = f"{name.upper()}-JOB{number:05d}-*.txt" if number else f"{name.upper()}-JOB*.txt"
    return sorted(config.JOBS_DIR.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["list", "show", "summary", "printer"])
    ap.add_argument("jobname", nargs="?")
    ap.add_argument("--number", type=int)
    ap.add_argument("-n", type=int, default=20)
    a = ap.parse_args()
    if a.action == "list":
        for p in sorted(config.JOBS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:a.n]:
            d = json.loads(p.read_text())
            print(f"{d['job']:<8} JOB{d['number']:05d}  {'OK ' if d['ok'] else 'BAD'}  maxRC={d['max_rc']}  "
                  f"abends={','.join(d['abends']) or '-'}  {p.stem}")
        return 0
    if not a.jobname:
        ap.error("jobname required")
    if a.action == "printer":
        job = spool.find_job(spool.normalize(config.PRINTER1.read_bytes()), a.jobname.upper())
        if not job:
            return jobs.FAILED
        print(job.text)
        return 0
    files = saved(a.jobname, a.number)
    if not files:
        print(f"no saved output for {a.jobname}", file=sys.stderr)
        return jobs.FAILED
    target = files[0] if a.action == "show" else files[0].with_suffix(".json")
    print(target.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
