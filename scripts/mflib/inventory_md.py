"""Markdown overview of a legacy inventory (generated; facts from inventory.build plus hand-written interpretations)."""


def fact_sources(data: dict) -> set[str]:
    """Every 'file:line' that a generated fact points at."""
    r = data["rules"]
    found = {x["source"] for key in ("decisions", "rounding", "literals", "comment_claims") for x in r[key]}
    return found | {x["source"] for x in data["risks"]}


def check_interpretations(interp: dict, data: dict) -> list[str]:
    """Each interpretation / question must reference existing facts (by source location), name requirements as
    BR-xxx, and have a unique id."""
    sources, problems = fact_sources(data), []
    entries = interp.get("interpretations", []) + interp.get("questions", [])
    for entry in entries:
        for ref in entry.get("about", []):
            if ref not in sources:
                problems.append(f"{entry['id']}: {ref} is not a generated fact (code moved? re-review)")
        for req in entry.get("requirements", []):
            if not req.startswith("BR-"):
                problems.append(f"{entry['id']}: bad requirement id {req}")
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


def jobs_section(inv: dict) -> list[str]:
    out = ["## Jobs and steps", "", "Dataset access per step: resolved from the program's OPEN modes or the utility's "
           "conventions (SORTIN/SORTOUT, SYSUT1/SYSUT2, IDCAMS INFILE/OUTFILE/INDATASET/OUTDATASET); `+del` = deleted "
           "at step end. HERC02.BANK. prefix omitted.", ""]
    for j in inv["jobs"]:
        rows = []
        for s in j["steps"]:
            acc = "; ".join(f"{a['dsn'].replace('HERC02.BANK.', '')}{'(' + a['generation'] + ')' if a['generation'] else ''} "
                            f"{a['access']}{'+del' if a['deleted'] else ''}" for a in s["datasets"])
            rows.append([s["name"], s["program"], s["cond"], "yes" if s["report"] else "", acc])
        ph = f" placeholders: {', '.join(j['placeholders'])}" if j["placeholders"] else ""
        out += [f"### {j['name']} (`{j['source']}`){ph}", ""] + table(["Step", "Program", "COND", "Report", "Datasets"], rows)
    return out


def datasets_section(inv: dict) -> list[str]:
    rows = []
    for d in inv["datasets"]:
        def who(kinds):
            return ", ".join(sorted({f"{a['job']}.{a['step']}" for a in d["access"] if a["access"] in kinds}))
        rows.append([d["dsn"].replace("HERC02.BANK.", ""), "yes" if d["gdg"] else "",
                     who({"create"}), who({"write", "append", "update", "read+write"}), who({"read", "update", "read+write"}),
                     who({"delete"})])
    return ["## Permanent datasets", "", "Prefix HERC02.BANK.; temporaries (&&) are listed per step above.", ""] + \
        table(["Dataset", "GDG", "Created by", "Written/updated by", "Read by", "Deleted by"], rows)


def flow_section(inv: dict) -> list[str]:
    f = inv["flow"]
    out = ["## Batch flow", "", f"Scheduler definition: `{f['source']}` (operational dependency, not in the JCL).", "",
           f"- Daily order: {' -> '.join(f['daily'])}", f"- Month end only: {', '.join(f['month_end_only'])}",
           f"- Restart: {f['restart']['first_job']}, then the chain from {f['restart']['then_from']}",
           f"- Stop rule: {f['stop_rule']}; RC limits {f['max_rc']}", "",
           "Dataset dependencies between jobs (same day: producer earlier in the daily chain; next day: the consumer "
           "reads the previous business day's data):", ""]
    rows = [[e["from"], e["to"], e["dsn"].replace("HERC02.BANK.", ""), e["when"]]
            for e in inv["dataset_edges"] if e["when"] != "outside the daily chain"]
    return out + table(["Producer", "Consumer", "Dataset", "When"], rows)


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
           "**interpretation** / **open question** = hand-written analysis (analysis/banking/interpretations.json), "
           "each pointing at the facts it explains.", "",
           "### Decisions (fact)", "", "Decision branches of the rule subprograms, and branches elsewhere that set a "
           "reason code, a check flag or a return code. Requirement links come from reason-code literals and check "
           "flags in the code itself.", ""]
    rows = [[d["id"], d["program"], d["paragraph"], d["condition"], d["action"], ", ".join(d["requirements"]),
             f"`{d['source']}`"] for d in r["decisions"]]
    out += table(["Id", "Program", "Paragraph", "Condition", "Action", "Requirement (code)", "Source"], rows)
    out += ["### Rounding points (fact)", ""] + table(["Program", "Statement", "Source"],
                                                      [[x["program"], x["statement"], f"`{x['source']}`"] for x in r["rounding"]])
    out += ["### Hard-coded values in rule programs (fact)", ""] + table(
        ["Program", "Value", "Statement", "Source"],
        [[x["program"], x["value"], x["context"], f"`{x['source']}`"] for x in r["literals"]])
    out += ["### Comment claims (comment)", "", f"{len(r['comment_claims'])} source comments name a requirement "
            "(BR-xxx) or rounding rule (R1-R3); see rules.json `comment_claims`.", ""]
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


def render(data: dict, interp: dict) -> str:
    inv = data["inventory"]
    lines = ["# Banking application: legacy inventory", "",
             "Generated by `uv run scripts/analyse.py` from the sources only - do not edit (hand-written analysis: "
             "`interpretations.json`). Machine-readable: `inventory.json`, `rules.json`, `risks.json`.", "",
             f"{len(inv['programs'])} programs, {len(inv['copybooks'])} copybooks, {len(inv['jobs'])} jobs, "
             f"{len(inv['datasets'])} permanent datasets, {len(data['rules']['decisions'])} decision rules, "
             f"{len(data['risks'])} risk findings.", ""]
    lines += ["Analyser limits (not used by this application today): continued literals (`-` in column 7), "
              "OCCURS DEPENDING ON, REDEFINES longer than its target, PARM= values with blanks, JCL comments after a "
              "continuation comma; PERFORM ... UNTIL text is taken to the end of the sentence.", ""]
    for section in (programs_section(inv), jobs_section(inv), datasets_section(inv), flow_section(inv),
                    layouts_section(inv), rules_section(data, interp), risks_section(data)):
        lines += section
    return "\n".join(lines).rstrip() + "\n"
