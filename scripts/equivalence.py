"""Workflow cases of the online bank that every implementation must pass: tests/equivalence/v1/, contract modernization/online/CONTRACT.md.

Usage: uv run scripts/equivalence.py [--show] [--impl kicks|dotnet|web] [--confirm] [CASE ...]     (default: all cases)
kicks: the reference, driven through 3270 screens and the batch jobs. It resets HERC02.OBANK.*: staging copies only, or --confirm.
dotnet: the application of modernization/online on this computer, with temporary data; needs no MVS.
web: the same application through its browser pages.
A case is a list of steps with expected answers in words of the contract, derived by hand. Evidence: results/equivalence/<time>-<impl>.json
Exit: 0 all pass | 2 any difference | 3 timeout | 4 not reachable | 5 usage
"""
import argparse
import json
import sys
import time
import traceback
from collections.abc import Iterator
from pathlib import Path

import bank
import dotnetbank
import kicksbank
import obank
import webbank
from mflib import chain, config, jobs, lock

CASES = config.REPO / "tests" / "equivalence" / "v1"
IMPLEMENTATIONS = {"kicks": kicksbank.KicksBank, "dotnet": dotnetbank.DotnetBank, "web": webbank.WebBank}  # an implementation: perform(step) -> answer, reset(), close()
NOT_INPUT = {"expect", "note"}  # keys of a step; the others say who acts (as), what (do) and with which input


def cases() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted(CASES.glob("[0-9]*.json"))}


def matches(got, want) -> bool:
    """`want` names what must be there: more fields in `got` are allowed, more list elements are not. null: absent. any_of: one of several."""
    if isinstance(want, dict) and "any_of" in want:
        return any(matches(got, one) for one in want["any_of"])
    if isinstance(want, dict):
        return isinstance(got, dict) and all(matches(got.get(key), value) for key, value in want.items())
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and all(map(matches, got, want))
    return got == want


def words(given: dict) -> str:
    return " ".join(map(str, given.values()))


def show(names: list[str]) -> int:
    """The table of expected answers, for people; nothing is run."""
    for name in names:
        case = cases()[name]
        print(f"\n{name}: {case['about']}", *(f"    {line}" for line in case["by_hand"]), sep="\n")
        for number, step in enumerate(case["steps"], 1):
            print(f"  {number:2} {words({k: v for k, v in step.items() if k not in NOT_INPUT}):<62} -> {json.dumps(step['expect'])}")
    return jobs.OK


def play(name: str, case: dict, implementation) -> Iterator[dict]:
    implementation.reset()
    for number, step in enumerate(case["steps"], 1):
        given = {key: value for key, value in step.items() if key not in NOT_INPUT}
        got = implementation.perform(dict(given))
        ok = matches(got, step["expect"])
        print(f"  {'PASS' if ok else 'FAIL'} {name} {number} {words(given)[:110]}" + ("" if ok else f"\n       got  {got}\n       want {step['expect']}"), flush=True)
        yield {"case": name, "step": number, "ok": ok, "got": got} | step


def run(names: list[str], impl: str) -> int:
    found, done = cases(), []
    implementation = IMPLEMENTATIONS[impl]()
    for name in names or found:
        print(f"== {name}: {found[name]['about']}")
        try:
            done.extend(play(name, found[name], implementation))
        except (jobs.JobTimeout, OSError):
            raise
        except Exception as e:  # the other cases and the evidence file must follow whatever happens
            traceback.print_exc()
            done.append({"case": name, "ok": False, "got": repr(e)})
        finally:
            implementation.close()
    out = config.RESULTS / "equivalence" / f"{time.strftime('%Y%m%d-%H%M%S')}-{impl}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"commit": chain.git_head(), "implementation": impl, "steps": done}, indent=1) + "\n")
    passed = sum(d["ok"] for d in done)
    print(f"{passed}/{len(done)} steps as expected  {impl}  evidence: {out}")
    return jobs.OK if passed == len(done) else jobs.FAILED


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*", choices=[*cases(), []])
    ap.add_argument("--show", action="store_true", help="print the expected answers and run nothing")
    ap.add_argument("--impl", default="kicks", choices=list(IMPLEMENTATIONS))
    ap.add_argument("--confirm", action="store_true", help="kicks on the normal MVS: deletes the online bank's data")
    a = ap.parse_args()
    if a.show:
        return show(a.cases or list(cases()))
    if a.impl == "kicks" and not bank.may_reset(obank.PREFIX, a.confirm):
        return jobs.USAGE
    return jobs.guarded(lambda: run(a.cases, a.impl))


if __name__ == "__main__":
    with lock.experiment_guard():
        sys.exit(main())
