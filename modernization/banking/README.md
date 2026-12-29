# Banking batch system: modern implementations (Phase F)

The legacy reference is the COBOL-68/JCL application in `banking/` (rules: docs/banking/REQUIREMENTS.md;
inventory: analysis/banking/). Every implementation here runs the same jobs through one contract
(`CONTRACT.md`) and is checked against the same QA-approved golden masters:

    uv run scripts/banktest.py --impl NAME [CASE ...]      # local, no MVS; evidence in results/banktest/NAME/

| Name | Language | Strategy | Source | Status |
|---|---|---|---|---|
| python-semantic | Python 3 (stdlib, `decimal`) | semantic | python/semantic | 10/10 cases, golden match |
| python-direct | Python 3 (stdlib, `decimal`) | direct translation | python/direct | 10/10 cases, golden match |
| python-architectural | Python 3 (stdlib, `decimal`) | architectural | python/architectural | 10/10 cases, golden match |
| csharp-semantic | C# (.NET 10, `decimal`) | semantic | csharp/semantic | 10/10 cases, golden match |
| java-semantic | Java (OpenJDK 27, `BigDecimal`) | semantic | java/semantic | 10/10 cases, golden match |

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
- **Dataset lifetimes:** WORK.HIST survives BKCOMIT; BKINT appends to whatever WORK.HIST exists. When BKPOST is
  skipped, reconciliation therefore sees the previous day's postings (failures case, BR-R03 FAIL).
- **Refusals do not touch outputs:** a refused BKVAL leaves the previous WORK.VALID/VALREJ/VALCTL in place.
- **Edited numbers:** leading minus in a fixed position, zero suppression with commas, signed zero-filled dumps;
  a negative remainder prints `-        0.004383`.
- **Rounding:** only R1 (6 decimals) and R2 (cents), both half away from zero; Python's default `round()` is
  half-even and would differ.
- **Abend state:** on MVS an abend in BKPOST leaves the masters partly updated (completed REWRITEs stay); the
  direct translation reproduces that, the semantic implementation leaves them unchanged, and the architectural one
  discards the whole job (unit of work: even the CLEAN deletions of the previous day's work files are undone). Both restart to the same results (BR-O04), but an operator inspecting the masters after
  the abend would see different data.
- **Calendar:** the legacy date check accepts year 0000 (Gregorian leap rule applied to it); Python's `calendar`
  rejects year 0, so the semantic version handles it explicitly.

## Architectural implementation (python/architectural)
Layers: `domain` (entities with behaviour, ordered policy tables, business calendar, money/rounding),
`application` (one use case per legacy job, grouped by business process), `infrastructure` (JSON datastore with a
unit of work: a job's changes are committed together when it ends, discarded when it abends), `reporting`
(a general COBOL PICTURE formatter with MOVE truncation semantics, report builder), `cli` (the contract adapter).
Job steps, temporary datasets and the JCL COND logic do not exist here; only their observable effect does.
