"""Legacy inventory of the banking application, built only from its sources (COBOL, copybooks, JCL, scheduler
definition and requirements). Every entry carries its source location. Tags:
  fact     - extracted deterministically from code (what the source does)
  comment  - a claim made by a source comment (what the source says it does; not verified by extraction)
Interpretations and open questions are hand-written separately (analysis/<app>/interpretations.json)."""
import re
from pathlib import Path

from . import chain, cobolscan, jclscan, config

VERBS = {"MOVE", "PERFORM", "ADD", "SUBTRACT", "COMPUTE", "DIVIDE", "MULTIPLY", "WRITE", "READ", "REWRITE",
         "CALL", "GO", "STOP", "GOBACK", "DISPLAY", "OPEN", "CLOSE", "IF", "ELSE"}
RULE_PROGRAMS = re.compile(r"^BK[A-Z]RULE$|^BKDATE$|^BKPFEE$|^BKETEXT$")


def rel(path) -> str:
    return str(Path(path).resolve().relative_to(config.REPO))


def requirement_codes(text: str) -> dict[str, str]:
    """Reason code -> requirement id, from lines like '- **BR-V01** ... `V01`.'"""
    codes = {}
    for m in re.finditer(r"\*\*(BR-[A-Z]\d{2})\*\*(.*?)(?=\n- |\n\n|\n#|\Z)", text, re.S):
        for code in re.findall(r"`([A-Z]\d{2})`", m[2]):
            codes.setdefault(code, m[1])
    return codes


def scan(app: Path) -> tuple[dict, dict]:
    lib = app / "copybooks"
    programs = {p.name: p for p in (cobolscan.scan_program(f, lib) for f in sorted((app / "cobol").glob("*.cbl")))}
    jobs = {j.name: j for j in (jclscan.scan_job(f) for f in sorted((app / "jcl").glob("*.jcl")))}
    return programs, jobs


# ---------- inventory ----------

def program_entry(p: cobolscan.Program) -> dict:
    modes = {}
    for o in p.opens:
        modes.setdefault(o["file"], set()).add(o["mode"])
    return {
        "name": p.name, "source": rel(p.path), "lines": p.lines,
        "kind": "subprogram" if p.using else "main",
        "using": p.using,
        "copybooks": sorted({m for m, _ in p.copies}),
        "calls": [{"program": c["program"], "line": c["line"], "paragraph": c["paragraph"]} for c in p.calls],
        "files": [{"fd": fd, "dd": f["dd"], "organisation": f["org"], "line": f["line"],
                   "record_key": f.get("record_key"), "nominal_key": f.get("nominal_key"),
                   "record_size": p.fd_sizes.get(fd), "blocking": p.fd_blocking.get(fd),
                   "open_modes": sorted(modes.get(fd, []))} for fd, f in p.files.items()],
        "paragraphs": p.paragraphs,
        "return_codes": p.return_codes,
        "go_to": p.gotos,
    }


def copybook_entries(app: Path, programs: dict) -> list[dict]:
    out = []
    for path in sorted((app / "copybooks").glob("*.cpy")):
        roots = cobolscan.scan_copybook(path)
        out.append({"name": path.stem, "source": rel(path),
                    "used_by": sorted(p.name for p in programs.values() if path.stem in {m for m, _ in p.copies}),
                    "records": [{"name": r.name, "size": r.size, "fields": cobolscan.layout_rows(r)} for r in roots]})
    return out


def job_entries(jobs: dict, programs: dict) -> list[dict]:
    out = []
    for j in jobs.values():
        steps = []
        for s in j.steps:
            steps.append({"name": s.name, "line": s.line, "program": s.pgm, "cond": s.cond,
                          "utility": s.pgm in jclscan.UTILITIES,
                          "report": any(d.sysout == "Z" for d in s.dds),
                          "datasets": jclscan.access(s, programs.get(s.pgm))})
        out.append({"name": j.name, "source": rel(j.path), "placeholders": j.placeholders, "steps": steps})
    return out


def dataset_entries(job_list: list[dict]) -> list[dict]:
    """Permanent datasets (temporaries && excluded) with every access, and whether a GDG base is defined."""
    sets: dict[str, dict] = {}
    for j in job_list:
        for s in j["steps"]:
            for a in s["datasets"]:
                if a["dsn"].startswith("&&") or "{" in a["dsn"]:
                    continue
                d = sets.setdefault(a["dsn"], {"dsn": a["dsn"], "gdg": False, "access": []})
                d["gdg"] |= a["how"] == "IDCAMS DEFINE GDG" or a["generation"] is not None
                d["access"].append({"job": j["name"], "step": s["name"], "access": a["access"],
                                    "generation": a["generation"], "deleted": a["deleted"],
                                    "source": f"{j['source']}:{a['line']}"})
    return sorted(sets.values(), key=lambda d: d["dsn"])


def flow() -> dict:
    """Operational dependencies from the scheduler definition (scripts/mflib/chain.py), not from JCL."""
    return {"source": "scripts/mflib/chain.py", "daily": chain.DAILY, "month_end_only": sorted(chain.MONTH_END_ONLY),
            "restart": {"first_job": "BKREST", "then_from": chain.RESTART_FROM},
            "stop_rule": "next job only if the previous one is verified (highest RC <= limit, no abend)",
            "max_rc": {"default": 4} | chain.MAX_RC}


def dataset_edges(datasets: list[dict], order: list[str]) -> list[dict]:
    """Producer -> consumer job pairs through a permanent dataset; 'when' from the daily-chain order: a consumer
    earlier in the chain than its producer reads the previous business day's data."""
    edges = []
    for d in datasets:
        writers = {a["job"] for a in d["access"] if a["access"] in ("write", "create", "append", "update")}
        readers = {a["job"] for a in d["access"] if a["access"] in ("read", "update", "read+write")}
        for w in sorted(writers):
            for r in sorted(readers - {w}):
                same = (order.index(w) < order.index(r)) if w in order and r in order else None
                edges.append({"from": w, "to": r, "dsn": d["dsn"],
                              "when": {True: "same day", False: "next day", None: "outside the daily chain"}[same]})
    return edges


# ---------- rules ----------

def branches(tokens: list[cobolscan.Token]) -> list[dict]:
    """Split an IF sentence into branches: {condition, actions, line}. ELSE IF chains give one branch per IF;
    a final ELSE gives condition 'OTHERWISE'."""
    out, cur, mode = [], None, None
    for t in tokens:
        if t.text == "ELSE":
            mode = "else"
            continue
        if t.text == "IF" and (cur is None or mode == "else"):
            cur = {"condition": [], "actions": [], "line": t.line}
            out.append(cur)
            mode = "cond"
            continue
        if mode == "else":
            cur = {"condition": ["OTHERWISE"], "actions": [], "line": t.line}
            out.append(cur)
            mode = "act"
        if mode == "cond" and t.text in VERBS:
            mode = "act"
        cur["condition" if mode == "cond" else "actions"].append(t.text)
    return [{"condition": " ".join(b["condition"]), "actions": " ".join(b["actions"]), "line": b["line"]} for b in out]


def header_claims(p: cobolscan.Program) -> list[str]:
    """Requirement ids named in the program's comments."""
    return sorted(set(re.findall(r"BR-[A-Z]\d{2}", " ".join(t for _, t in p.comments))))


def links(text: str, codes: dict[str, str]) -> list[str]:
    found = {codes[c] for c in re.findall(r"'([A-Z]\d{2})'", text) if c in codes}
    found |= {f"BR-R0{n}" for n in re.findall(r"RT-R0(\d)", text)}
    return sorted(found)


def program_rules(p: cobolscan.Program, codes: dict[str, str]) -> list[dict]:
    """Decision branches of rule subprograms, and branches elsewhere that set a reason code, a check flag, or RC."""
    src, claims, rule_program = rel(p.path), header_claims(p), RULE_PROGRAMS.match(p.name)
    out = []
    for para, s in p.procedure:
        if s.words[0] != "IF":
            continue
        for b in branches(s.tokens):
            decisive = re.search(r"MOVE '([A-Z]\d{2}|F|N)' TO|RETURN-CODE|PERFORM REFUSE", b["actions"])
            if not (rule_program or decisive):
                continue
            out.append({"program": p.name, "paragraph": para, "source": f"{src}:{b['line']}",
                        "condition": b["condition"], "action": b["actions"], "tag": "fact",
                        "requirements": links(b["condition"] + " " + b["actions"], codes),
                        "program_comment_claims": claims})
    return out


def arithmetic_rules(p: cobolscan.Program) -> list[dict]:
    """COMPUTE / DIVIDE / MULTIPLY statements with ROUNDED (rounding points) as facts."""
    out = []
    for _, s in p.procedure:
        w = s.words
        for i, k in enumerate(w):
            if k in ("COMPUTE", "DIVIDE", "MULTIPLY", "ADD", "SUBTRACT") and "ROUNDED" in w[i:i + 12]:
                stop = next((j for j in range(i + 1, len(w)) if w[j] in VERBS), len(w))
                out.append({"program": p.name, "source": f"{rel(p.path)}:{s.tokens[i].line}",
                            "statement": " ".join(w[i:stop]), "tag": "fact", "kind": "rounding"})
    return out


def comment_claims(p: cobolscan.Program) -> list[dict]:
    return [{"program": p.name, "source": f"{rel(p.path)}:{n}", "text": t, "tag": "comment",
             "requirements": sorted(set(re.findall(r"BR-[A-Z]\d{2}", t)))}
            for n, t in p.comments if re.search(r"BR-[A-Z]\d{2}|\bR[123]\b", t)]


def literals(p: cobolscan.Program) -> list[dict]:
    """Numeric literals with a decimal point or >= 100 in procedure code of rule programs (limits, fees, days)."""
    if not RULE_PROGRAMS.match(p.name):
        return []
    out = []
    for _, s in p.procedure:
        for t in s.tokens:
            if re.fullmatch(r"\d+(\.\d+)?", t.text) and ("." in t.text or int(t.text) >= 100):
                out.append({"program": p.name, "source": f"{rel(p.path)}:{t.line}", "value": t.text,
                            "context": s.text()[:160], "tag": "fact"})
    return out


# ---------- risks ----------

def risks(programs: dict, job_list: list[dict]) -> list[dict]:
    out = []

    def add(kind, severity, source, detail):
        out.append({"kind": kind, "severity": severity, "source": source, "detail": detail, "tag": "fact"})

    for p in programs.values():
        src = rel(p.path)
        for g in p.gotos:
            add("go-to", "low", f"{src}:{g['line']}", f"GO TO {g['target']} in {g['paragraph']}")
        for q in p.paragraphs:
            if q["end_line"] - q["line"] > 30:
                add("long-paragraph", "low", f"{src}:{q['line']}", f"{q['name']}: {q['end_line'] - q['line'] + 1} lines")
        for fd, f in p.files.items():
            if f["org"] == "DA-I":
                add("isam-interface", "medium", f"{src}:{f['line']}",
                    f"{fd}: VSAM KSDS reached through the ISAM interface (DA-I); key {f.get('record_key')} must not "
                    "start at byte 0; REWRITE updates only the record of the last READ")
        for r in (x for x in p.io if x["verb"] == "REWRITE"):
            add("rewrite-last-read", "medium", f"{src}:{r['line']}",
                f"REWRITE {r['target']}: correctness depends on the preceding READ of the same key")
        for x in p.return_codes:
            add("return-code-contract", "medium", f"{src}:{x['line']}",
                f"RETURN-CODE {x['value']} in {x['paragraph']}: callers (JCL COND, scheduler) depend on it")
        for c in p.displays:
            add("display-output", "low", f"{src}:{c['line']}", "DISPLAY to SYSOUT: operator-visible text")
    for j in job_list:
        for s in j["steps"]:
            for a in s["datasets"]:
                if a["access"] == "append":
                    add("append-disp-mod", "medium", f"{j['source']}:{a['line']}",
                        f"{j['name']}.{s['name']} appends to {a['dsn']} (DISP=MOD): a rerun appends twice")
                if a["access"] == "unresolved":
                    add("unresolved-access", "high", f"{j['source']}:{a['line']}", f"{a['dsn']} DD {a['dd']}")
            if s["cond"] is None and s is not j["steps"][0] and not s["utility"]:
                add("no-cond", "low", f"{j['source']}:{s['line']}", f"{j['name']}.{s['name']} runs whatever the previous step's RC")
    return out


def build(app: Path, requirements: Path) -> dict:
    programs, jobs = scan(app)
    codes = requirement_codes(requirements.read_text())
    job_list = job_entries(jobs, programs)
    datasets = dataset_entries(job_list)
    progs = [program_entry(p) for p in programs.values()]
    callers = {}
    for p in progs:
        for c in p["calls"]:
            callers.setdefault(c["program"], set()).add(p["name"])
    for p in progs:
        p["called_by"] = sorted(callers.get(p["name"], []))
        p["run_by"] = sorted({f"{j['name']}.{s['name']}" for j in job_list for s in j["steps"] if s["program"] == p["name"]})
    rules = [r for p in programs.values() for r in program_rules(p, codes)]
    return {
        "inventory": {"application": rel(app), "requirements": rel(requirements),
                      "programs": progs, "copybooks": copybook_entries(app, programs), "jobs": job_list,
                      "datasets": datasets, "flow": flow(), "dataset_edges": dataset_edges(datasets, chain.DAILY)},
        "rules": {"requirement_codes": codes,
                  "decisions": [r | {"id": f"D{i:03d}"} for i, r in enumerate(rules, 1)],
                  "rounding": [p for prog in programs.values() for p in arithmetic_rules(prog)],
                  "literals": [x for prog in programs.values() for x in literals(prog)],
                  "comment_claims": [c for prog in programs.values() for c in comment_claims(prog)]},
        "risks": risks(programs, job_list),
    }
