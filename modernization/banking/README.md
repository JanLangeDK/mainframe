# Banking batch system: modern implementations (Phase F)

The legacy reference is the COBOL-68/JCL application in `banking/` (rules: docs/banking/REQUIREMENTS.md;
inventory: analysis/banking/). Every implementation here runs the same jobs through one contract
(`CONTRACT.md`) and is checked against the same QA-approved golden masters:

    uv run scripts/banktest.py --impl NAME [CASE ...]      # local, no MVS; evidence in results/banktest/NAME/

| Name | Language | Strategy | Source | Status |
|---|---|---|---|---|
| python-semantic | Python 3 (stdlib, `decimal`) | semantic | python/semantic | 16/16 cases, golden match |
| python-direct | Python 3 (stdlib, `decimal`) | direct translation | python/direct | 16/16 cases, golden match |
| python-architectural | Python 3 (stdlib, `decimal`) | architectural | python/architectural | 16/16 cases, golden match |
| csharp-semantic | C# (.NET 10, `decimal`) | semantic | csharp/semantic | 16/16 cases, golden match |
| java-semantic | Java (OpenJDK 27, `BigDecimal`) | semantic | java/semantic | 16/16 cases, golden match |
| rust-semantic | Rust (stdlib, `i128` micro-units) | semantic | rust/semantic | 16/16 cases, golden match |

## Strategies (decision D-019)
- **Direct translation** keeps the legacy structure: one module per COBOL program and JCL step, the same record
  layouts and datasets, paragraphs as functions. Easiest to trace back to the COBOL; carries its structure along.
- **Semantic** re-expresses the business rules (BR-xxx) as pure functions over domain types with exact decimals,
  and keeps only the externally observable job behaviour (reports, return codes, datasets) from the legacy system.
- **Architectural** redesigns into maintainable modules (domain, application jobs, persistence, reporting) behind
  the same contract; behaviour preserved, internal structure free.

All three exist in Python. C#, Java and Rust implement the semantic strategy, so the language comparison is not
mixed with a strategy change.

## Behaviour that modernization must preserve (observed risks)
These legacy behaviours are visible in the golden masters and easy to "fix" by accident:
- **EBCDIC collating sequence** for sorts and key comparisons (letters sort before digits). An ASCII sort reorders
  the exception report as soon as ids mix letters and digits.
- **Dataset lifetimes:** WORK.HIST survives BKCOMIT. When BKPOST is
  skipped (BKINT is then refused, BR-O05), reconciliation therefore sees the previous day's postings (failures case, BR-R03 FAIL).
- **Refusals do not touch outputs:** a refused BKVAL leaves the previous WORK.VALID/VALREJ/VALCTL in place.
- **Edited numbers:** leading minus in a fixed position, zero suppression with commas, signed zero-filled dumps;
  a negative remainder prints `-        0.004383`.
- **Rounding:** only R1 (6 decimals) and R2 (cents), both half away from zero; Python's default `round()` is
  half-even and would differ.
- **Abend state:** on MVS an abend in BKPOST leaves the masters partly updated (completed REWRITEs stay); the
  direct translation reproduces that, the semantic implementation leaves them unchanged, and the architectural one
  discards the whole job (unit of work: even the CLEAN deletions of the previous day's work files are undone; only the stage POSTING, committed before, stays). Both restart to the same results (BR-O04), but an operator inspecting the masters after
  the abend would see different data.
- **Calendar:** the legacy date check accepts year 0000 (Gregorian leap rule applied to it); Python's `calendar`
  rejects year 0, so the semantic version handles it explicitly.

## Architectural implementation (python/architectural)
Layers: `domain` (entities with behaviour, ordered policy tables, business calendar, money/rounding),
`application` (one use case per legacy job, grouped by business process), `infrastructure` (JSON datastore with a
unit of work: a job's changes are committed together when it ends, discarded when it abends; the stage and the marks of the day (BR-O06) are committed on their own), `reporting`
(a general COBOL PICTURE formatter with MOVE truncation semantics, report builder), `cli` (the contract adapter).
Job steps, temporary datasets and the JCL COND logic do not exist here; only their observable effect does.

## Comparison and trade-offs
`uv run scripts/modcompare.py` tabulates the latest local evidence per implementation (files, non-blank source
lines, cases, golden matches, summed elapsed and child CPU seconds over all 137 job runs, volume case). Times are
per job process and are dominated by start-up (`uv run`, the JVM, the .NET host); only the Rust binary shows the
cost of the work itself. They are not a measure of MVS speed (the payroll COBOL vs Python timing is `scripts/compare.py`, see docs/ARCHITECTURE.md).

| Strategy | Traceability to the COBOL | Readability / change cost | Behavioural risk |
|---|---|---|---|
| Direct translation | High: one module per program, copybook byte layouts, JCL step lists | Low: carries the legacy structure (flags, paragraphs, step plumbing) | Lowest: it emulates the datasets and dispositions, so abend states match MVS |
| Semantic | Medium: rules keep their BR ids and order, I/O replaced | High: rules are pure functions over typed data | Medium: dataset lifetimes, collation and edited formats must be re-implemented on purpose |
| Architectural | Lowest: steps and work datasets disappear into use cases and a unit of work | Highest | Highest: transactional behaviour differs from MVS on abend; error paths outside the fixtures are redesigned |

## Behaviour the golden masters cannot see (from the reviews of each implementation)
- **Field overflow:** COBOL drops high-order digits when storing into a too-small field. The direct translation does
  the same for record fields (records.py) but widens working variables; the semantic and architectural versions keep
  exact values and only drop digits in edited report fields. Balances beyond the S9(11)V99 fields would differ.
- **Error paths outside the 16 cases:** a missing backup generation, missing BKHLIST selector or malformed HISTSPC
  is a JCL error on MVS but an exception (non-contract exit) in the modern versions.
- **Abend state:** see above; masters partly updated (MVS, direct), unchanged (semantic), whole job discarded
  (architectural). All restart to the uninterrupted results (BR-O04), which volume_restart checks.
- **Counters:** fixed-width COBOL counters (PIC 9(5), 9(7)) wrap; the modern counters widen.
- **Control records with spaces:** reading a missing control record gives blanks that COBOL compares and edits as
  data; the semantic versions substitute zeros, the direct translation raises S0C7 when such a field is compared.
