"""Markdown overview of a legacy inventory (generated; facts from inventory.build plus hand-written interpretations)."""
from .inventory import READS, WRITES, line_stamp

FACT_KEYS = ("decisions", "computations", "error_handling", "literals", "comment_claims")


def fact_sources(data: dict) -> set[str]:
    """Every 'file:line' that a generated fact points at."""
    r = data["rules"]
    found = {x["source"] for key in FACT_KEYS for x in r[key]}
    return found | {x["source"] for x in data["risks"]}


def check_interpretations(interp: dict, data: dict) -> list[str]:
    """Each interpretation / question references generated facts as 'file:line#hash'; the hash must still match
    the source line (else the code changed: re-review, then analyse.py --stamp). Requirements must exist."""
    sources, problems = fact_sources(data), []
    known = set(data["rules"]["requirement_ids"])
    entries = interp.get("interpretations", []) + interp.get("questions", [])
    for entry in entries:
        for ref in entry.get("about", []):
            loc, _, stamp = ref.partition("#")
            if loc not in sources:
                problems.append(f"{entry['id']}: {loc} is not a generated fact (code moved? re-review)")
            elif stamp != line_stamp(loc):
                problems.append(f"{entry['id']}: {loc} changed since review (re-review, then analyse.py --stamp)")
        for req in entry.get("requirements", []):
            if req not in known:
                problems.append(f"{entry['id']}: {req} is not a requirement in the requirements document")
    ids = [e["id"] for e in entries]
    problems += [f"duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    return problems


def table(headers: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "\\|") if c not in (None, "") else "" for c in r) + " |")
    return out + [""]


def programs_section(inv: dict) -> list[str]:
    rows = [[p["name"], p["kind"], p["lines"], ", ".join(p["copybooks"]),
             ", ".join(sorted({c["program"] for c in p["calls"]})), ", ".join(p["called_by"]), ", ".join(p["run_by"]),
             f"`{p['source']}`"] for p in inv["programs"]]
    graph = ["```mermaid", "flowchart LR"]
    graph += sorted({f"  {p['name']} --> {c['program']}" for p in inv["programs"] for c in p["calls"]})
    graph += ["```", ""]
    return ["## Programs", ""] + table(["Program", "Kind", "Lines", "Copybooks", "Calls", "Called by", "Run by", "Source"],
                                       rows) + ["### Call graph", ""] + graph


def jobs_section(inv: dict, prefix: str) -> list[str]:
    out = ["## Jobs and steps", "", "Dataset access per step: resolved from the program's OPEN modes (`conditional` = an "
           "OPEN inside an IF) or the utility's conventions (SORTIN/SORTOUT, SYSUT1/SYSUT2, IDCAMS INFILE/OUTFILE/"
           "INDATASET/OUTDATASET); `+del` = deleted at step end; `(all)` = a GDG base name, i.e. every generation. "
           f"{prefix} prefix omitted.", ""]
    for j in inv["jobs"]:
        rows = []
        for s in j["steps"]:
            acc = "; ".join(f"{a['dsn'].removeprefix(prefix)}{'(' + a['generation'] + ')' if a['generation'] else ''} "
                            f"{a['access']}{'+del' if a['deleted'] else ''}" for a in s["datasets"])
            rows.append([s["name"], s["program"], s["cond"], "yes" if s["report"] else "", acc])
        ph = f" placeholders: {', '.join(j['placeholders'])}" if j["placeholders"] else ""
        out += [f"### {j['name']} (`{j['source']}`){ph}", ""] + table(["Step", "Program", "COND", "Report", "Datasets"], rows)
    return out


def datasets_section(inv: dict, prefix: str) -> list[str]:
    rows = []
    for d in inv["datasets"]:
        def who(kinds, mark=False):
            return ", ".join(sorted({f"{a['job']}.{a['step']}" + ("?" if mark and "conditional" in a["access"] else "")
                                     for a in d["access"] if a["access"] in kinds}))
        rows.append([d["dsn"].removeprefix(prefix), "yes" if d["gdg"] else "", who({"create", "create-empty"}),
                     who(WRITES - {"create", "create-empty"}, mark=True), who(READS), who({"delete"})])
    return ["## Permanent datasets", "", f"Prefix {prefix}; temporaries (&&) are listed per step above. `?` = the "
            "write is conditional (an OPEN inside an IF).", ""] + \
        table(["Dataset", "GDG", "Created by", "Written/updated by", "Read by", "Deleted by"], rows)


def flow_section(inv: dict, prefix: str) -> list[str]:
    f = inv["flow"]
    if not f:
        return []
    out = ["## Batch flow", "", f"Scheduler definition: `{f['source']}` (operational dependency, not in the JCL).", "",
           f"- Daily order: {' -> '.join(f['daily'])}", f"- Month end only: {', '.join(f['month_end_only'])}",
           f"- Restart: {f['restart']['first_job']}, then the chain from {f['restart']['then_from']}",
           f"- Highest step RC accepted before the next job: {f['max_rc']}", "",
           "Dataset dependencies between jobs (same day: producer earlier in the daily chain; next day: the consumer "
           "reads the previous business day's data):", ""]
    rows = [[e["from"], e["to"], e["dsn"].removeprefix(prefix), e["when"]]
            for e in inv["dataset_edges"] if e["when"] != "outside the daily chain"]
    outside = sorted({f"{e['from']} -> {e['to']}" for e in inv["dataset_edges"]
                      if e["when"] == "outside the daily chain"})
    return out + table(["Producer", "Consumer", "Dataset", "When"], rows) + [
        f"Outside the daily chain (setup, restart, listings; per dataset in inventory.json): {', '.join(outside)}.", ""]


def layouts_section(inv: dict) -> list[str]:
    out = ["## Record layouts", "", "Pos = 1-based byte position (JSON `offset` is 0-based). Sizes computed from the "
           "PICTURE and USAGE clauses (COMP-3: digits/2+1 bytes).", ""]
    for c in inv["copybooks"]:
        for r in c["records"]:
            rows = [["  " * f["depth"] + f["name"], f["level"], f["offset"] + 1, f["size"] * f["occurs"],
                     f["pic"], f["usage"] if f["usage"] != "DISPLAY" else "",
                     f["occurs"] if f["occurs"] > 1 else "", f["redefines"],
                     ", ".join(f"{n}={v}" for n, v in f["conditions"])] for f in r["fields"]]
            out += [f"### {c['name']}: {r['name']} ({r['size']} bytes) - used by {', '.join(c['used_by']) or 'none'}", ""]
            out += table(["Field", "Lvl", "Pos", "Size", "PIC", "Usage", "Occurs", "Redefines", "88 conditions"], rows)
    return out


def rules_section(data: dict, interp: dict) -> list[str]:
    r = data["rules"]
    out = ["## Business rules", "", "Tags: **fact** = extracted from code; **comment** = claimed by a source comment; "
           "**interpretation** / **open question** = hand-written analysis (interpretations.json), each pointing at "
           "the facts it explains (`file:line#hash` of the reviewed source line).", "",
           "### Decisions (fact)", "", "Every IF branch. Category: rule = in a rule subprogram, decision = elsewhere, "
           "control = end-of-file loop logic. Requirement (code) = linked by a reason-code literal in the branch; "
           "declared = linked by a field name mapped in config.json.", ""]
    rows = [[d["id"], d["category"], d["program"], d["paragraph"], d["condition"], d["action"],
             ", ".join(d["requirements"]), ", ".join(d["declared_requirements"]), f"`{d['source']}`"]
            for d in r["decisions"] if d["category"] != "control"]
    out += table(["Id", "Category", "Program", "Paragraph", "Condition", "Action", "Requirement (code)", "Declared",
                  "Source"], rows)
    out += [f"{sum(d['category'] == 'control' for d in r['decisions'])} control branches are in rules.json only.", ""]
    out += ["### Computations and rounding points (fact)", "", "Every COMPUTE, and ADD / SUBTRACT / DIVIDE / MULTIPLY "
            "with GIVING or ROUNDED. Plain ADD / SUBTRACT (balance updates, totals) are not listed.", ""] + table(
        ["Program", "Paragraph", "Statement", "Rounded", "Source"],
        [[x["program"], x["paragraph"], x["statement"], "yes" if x["rounded"] else "", f"`{x['source']}`"]
         for x in r["computations"]])
    out += ["### Error handling (fact)", ""] + table(
        ["Program", "Statement", "Clause", "Action", "Source"],
        [[x["program"], x["statement"], x["clause"], x["action"], f"`{x['source']}`"] for x in r["error_handling"]])
    out += ["### Hard-coded values in rule programs (fact)", ""] + table(
        ["Program", "Value", "Statement", "Source"],
        [[x["program"], x["value"], x["context"], f"`{x['source']}`"] for x in r["literals"]])
    out += ["### Comment claims (comment)", "", f"{len(r['comment_claims'])} source comments name a requirement "
            "(BR-xxx) or rounding rule (R1-R3); see rules.json `comment_claims`.", ""]
    out += ["### Requirement coverage", "", "Per requirement: decision facts linked by reason code or declared field, "
            "comment claims, interpretations. A requirement with none of these is not traced to code by the analysis.",
            ""] + table(["Requirement", "Facts", "Comment claims", "Interpretations"],
                        [[c["requirement"] + ("" if c["facts"] or c["comment_claims"] or c["interpretations"]
                                              else " **unlinked**"),
                          ", ".join(f"`{x}`" for x in c["facts"]), len(c["comment_claims"]),
                          ", ".join(c["interpretations"])] for c in r["coverage"]])
    out += ["### Interpretations (interpretation)", ""] + table(
        ["Id", "Meaning", "Requirements", "Facts"],
        [[i["id"], i["text"], ", ".join(i.get("requirements", [])), ", ".join(f"`{a}`" for a in i["about"])]
         for i in interp.get("interpretations", [])])
    out += ["### Open questions (open question)", ""] + table(
        ["Id", "Question", "Facts"],
        [[q["id"], q["text"], ", ".join(f"`{a}`" for a in q["about"])] for q in interp.get("questions", [])])
    return out


def risks_section(data: dict) -> list[str]:
    rows = [[x["severity"], x["kind"], x["detail"], f"`{x['source']}`"]
            for x in sorted(data["risks"], key=lambda x: (["high", "medium", "low"].index(x["severity"]), x["kind"]))]
    return ["## Technical debt and modernization risks (fact)", ""] + table(["Severity", "Kind", "Detail", "Source"], rows)


def render(data: dict, interp: dict, cfg: dict) -> str:
    inv, prefix = data["inventory"], cfg.get("dsn_prefix", "")
    lines = [f"# {cfg['title']}: legacy inventory", "",
             "Generated by `uv run scripts/analyse.py` from the sources only - do not edit (hand-written analysis: "
             "`interpretations.json`). Machine-readable: `inventory.json`, `rules.json`, `risks.json`.", "",
             f"{len(inv['programs'])} programs, {len(inv['copybooks'])} copybooks, {len(inv['jobs'])} jobs, "
             f"{len(inv['datasets'])} permanent datasets, {len(data['rules']['decisions'])} IF branches, "
             f"{len(data['risks'])} risk findings.", ""]
    lines += ["Analyser limits: continued literals (`-` in column 7), OCCURS DEPENDING ON, REDEFINES longer than "
              "its target, 77-level items after a group, COPY REPLACING, procedure SECTIONs, PARM= values with blanks, "
              "JCL comments after a continuation comma; a nested IF stays inside its branch's action text; "
              "PERFORM ... UNTIL text runs to the end of the sentence; an OPEN inside an IF is reported as conditional, not by which "
              "input selects it; JCL interpretation stamps hash one line (COBOL: the whole sentence).", ""]
    for section in (programs_section(inv), jobs_section(inv, prefix), datasets_section(inv, prefix),
                    flow_section(inv, prefix),
                    layouts_section(inv), rules_section(data, interp), risks_section(data)):
        lines += section
    return "\n".join(lines).rstrip() + "\n"
