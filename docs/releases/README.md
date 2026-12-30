# Release evidence

One file per release: what was tested, where, and with which result. It is written by `scripts/release.py create` from the logs of an acceptance run; nobody types results.

## For a reviewer without the Mac
1. `git clone`, install [uv](https://docs.astral.sh/uv/), then `uv run scripts/offline.py` (about 10 seconds, no other packages). It runs the unit tests and checks the golden
   masters, the manifests here and the absence of secrets.
2. `uv run scripts/release.py verify NAME`: the expected results of the tested commit are the ones the manifest names, and the QA review is the one that belongs to it.
   It also counts the expected results that changed since.
3. `git checkout COMMIT` gives the exact source that was tested.

## What it proves, and what not
| Evidence | Kind |
|---|---|
| `scripts/offline.py`, `release.py verify` | You ran it yourself |
| Suites marked `Mac, offline` | Recorded; you can repeat them (`banktest.py --impl NAME`) |
| Suites marked `MVS, staging copy x` | Recorded on the owner's Mac. Job names, JES2 numbers and return codes are copied from the logs. You cannot repeat them without MVS |

The logs are not published: `log_sha256` lets the owner show later that a log is the original one. A manifest is not signed; it is as trustworthy as the commit that added it.
`verify` does not notice an edited return code, a suite taken out, an edited log checksum or commit (another commit with the same expected results passes). The secret check reads the tracked files, not the history.

## Fields
`format` 1; `name`; `created`; `commit` (tested source); `environment`; `scope`; `suites`: per suite `exit` (0 = pass), `where`, `jobs` ("name number verdict"), `log_sha256`;
`fixtures`: checksum of every file under tests/golden, tests/banking, tests/online, tests/equivalence (since plan 19) and tests/cases in that commit; `qa`: review file, its checksum, verdict;
`qa_runs`: reports of confined QA runs (scripts/qarun.py: commit, snapshot and runner checksums, verdict); `open_findings`.

## CI
`scripts/offline.py` is ready to be a CI job. None is enabled: GitHub Actions on a private repository can cost money, which is the owner's decision.
