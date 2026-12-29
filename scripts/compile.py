"""Compile (and by default link + run) a COBOL-68 program on MVS; report real compiler/link/run results.

Usage: uv run scripts/compile.py cobol/PROG.cbl [--compile-only] [--input DD=FILE ...] [--output DD ...]
       [--copybooks DIR] [--jobname NAME] [--timeout SECS]
Exit:  0 ok | 1 RC above 4 | 2 compile/link error, abend, step skipped, runtime error | 3 timeout | 4 unreachable | 5 usage
"""
import argparse
import sys
from pathlib import Path

from mflib import cobol, config, jobs, lock


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=config.sandbox_path)
    ap.add_argument("--compile-only", action="store_true")
    ap.add_argument("--input", action="append", default=[], metavar="DD=FILE", type=config.sandbox_path)
    ap.add_argument("--output", action="append", default=[], metavar="DD")
    ap.add_argument("--copybooks", type=config.sandbox_path, default=str(config.REPO / "copybooks"))
    ap.add_argument("--jobname")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args()
    path = Path(a.source)
    try:
        source = path.read_text()
        inputs = {dd.upper(): Path(f).read_text() for dd, f in (i.split("=", 1) for i in a.input)}
        copybooks = cobol.load_copybooks(source, Path(a.copybooks))
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return jobs.USAGE
    name = (a.jobname or path.stem).upper()[:8]
    jcl = cobol.build_jcl(name, source, copybooks, run=not a.compile_only, inputs=inputs,
                          outputs=[o.upper() for o in a.output])
    (config.RESULTS / "jcl").mkdir(parents=True, exist_ok=True)
    (config.RESULTS / "jcl" / f"{name}.jcl").write_text(jcl)
    return jobs.run_and_report(jcl, a.timeout)


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
