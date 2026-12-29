"""Legacy inventory of a COBOL-68/JCL application (settings: analysis/<app>/config.json), built only from its
sources (COBOL, copybooks, JCL, scheduler definition and requirements). Every entry carries its source location. Tags:
  fact     - extracted deterministically from code (what the source does)
  comment  - a claim made by a source comment (what the source says it does; not verified by extraction)
Interpretations and open questions are hand-written separately (analysis/<app>/interpretations.json)."""
import hashlib
import importlib
import re
from pathlib import Path

from . import cobolscan, jclscan, config

VERBS = {"MOVE", "PERFORM", "ADD", "SUBTRACT", "COMPUTE", "DIVIDE", "MULTIPLY", "WRITE", "READ", "REWRITE",
         "CALL", "GO", "STOP", "GOBACK", "DISPLAY", "OPEN", "CLOSE", "IF", "ELSE"}
WRITES = {"write", "create", "create-empty", "append", "update", "read+write", "read+conditional-write"}
READS = {"read", "update", "read+write", "read+conditional-write"}


def rel(path) -> str:
    return str(Path(path).resolve().relative_to(config.REPO))


# Lab conventions, overridable per application in analysis/<app>/config.json.
DEFAULTS = {
    "requirement_id": r"BR-[A-Z]\d{2}",
    "reason_code": r"[A-Z]\d{2}",
    "comment_claim": r"BR-[A-Z]\d{2}|\bR[123]\b",
    "control_flag": r"EOF",
    "default_max_rc": 4,
    "folders": {"cobol": "cobol", "copybooks": "copybooks", "jcl": "jcl"},
}


def line_stamp(location: str) -> str:
    """Short hash of the statement at 'file:line': for COBOL the whole sentence containing the line, else the line
    (an interpretation is stale when it changes)."""
    path, _, n = location.rpartition(":")
    text, n = (config.REPO / path).read_text(), int(n)
    if path.endswith((".cbl", ".cpy")):
        code = next((s.text() for s in cobolscan.sentences(text) if s.line <= n <= s.end_line),
                    text.splitlines()[n - 1][6:72].strip())
    else:
        code = text.splitlines()[n - 1].strip()
    return hashlib.sha256(code.encode()).hexdigest()[:8]


def requirement_ids(text: str, cfg: dict) -> list[str]:
    return sorted(set(re.findall(rf"\*\*({cfg['requirement_id']})\*\*", text)))


def requirement_codes(text: str, cfg: dict) -> dict[str, str]:
    """Reason code -> requirement id, from requirement lines like '- **BR-V01** ... `V01`.'"""
    codes = {}
    for m in re.finditer(rf"\*\*({cfg['requirement_id']})\*\*(.*?)(?=\n- |\n\n|\n#|\Z)", text, re.S):
        for code in re.findall(rf"`({cfg['reason_code']})`", m[2]):
            codes.setdefault(code, m[1])
    return codes


def scan(app: Path, folders: dict) -> tuple[dict, dict]:
    lib = app / folders["copybooks"]
    programs = {p.name: p for p in (cobolscan.scan_program(f, lib)
                                    for f in sorted((app / folders["cobol"]).glob("*.cbl")))}
    jobs = {j.name: j for j in (jclscan.scan_job(f) for f in sorted((app / folders["jcl"]).glob("*.jcl")))}
    return programs, jobs


# ---------- inventory ----------

def is_local(item: cobolscan.Item, p: cobolscan.Program) -> bool:
    """Record defined in the program itself (not expanded from a copybook)."""
    name = Path(p.path).name
    return item.source == name and all(c.source == name for c in item.children)


def program_entry(p: cobolscan.Program) -> dict:
    modes = {}
    for o in p.opens:
        modes.setdefault(o["file"], set()).add(o["mode"])
    return {
        "name": p.name, "source": rel(p.path), "lines": p.lines,
        "kind": "subprogram" if p.using else "main",
        "using": p.using,
        "copybooks": sorted({m for m, _ in p.copies}),
        "calls": [{"program": c["program"], "using": c["using"], "line": c["line"], "paragraph": c["paragraph"]}
                  for c in p.calls],
        "files": [{"fd": fd, "dd": f["dd"], "organisation": f["org"], "line": f["line"],
                   "record_key": f.get("record_key"), "nominal_key": f.get("nominal_key"),
                   "record_size": p.fd_sizes.get(fd), "blocking": p.fd_blocking.get(fd),
                   "open_modes": sorted(modes.get(fd, []))} for fd, f in p.files.items()],
        "paragraphs": p.paragraphs,
        "local_layouts": {sec: [{"name": r.name, "size": r.size, "line": r.line, "fields": cobolscan.layout_rows(r)}
                                for r in roots if is_local(r, p)] for sec, roots in p.records.items()},
        "return_codes": p.return_codes,
        "go_to": p.gotos,
    }


def copybook_entries(lib: Path, programs: dict) -> list[dict]:
    out = []
    for path in sorted(lib.glob("*.cpy")):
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
    """Permanent datasets (temporaries && excluded) with every access, and whether a GDG base is defined.
    A GDG base name on a DD (no generation) is marked generation 'all' in the step entries too."""
    steps = [(j, s, a) for j in job_list for s in j["steps"] for a in s["datasets"]
             if not a["dsn"].startswith("&&") and "{" not in a["dsn"]]
    gdgs = {a["dsn"] for _, _, a in steps if a["how"] == "IDCAMS DEFINE GDG" or a["generation"] is not None}
    sets: dict[str, dict] = {}
    for j, s, a in steps:
        if a["dsn"] in gdgs and a["dd"] and a["generation"] is None and a["access"] == "read":
            a["generation"] = "all"
        d = sets.setdefault(a["dsn"], {"dsn": a["dsn"], "gdg": a["dsn"] in gdgs, "access": []})
        d["access"].append({"job": j["name"], "step": s["name"], "access": a["access"],
                            "generation": a["generation"], "deleted": a["deleted"],
                            "source": f"{j['source']}:{a['line']}"})
    return sorted(sets.values(), key=lambda d: d["dsn"])


def flow(cfg: dict) -> dict:
    """Operational dependencies from the scheduler definition named in the app config, not from JCL."""
    sc = cfg.get("scheduler")
    if not sc:
        return {}
    mod = importlib.import_module(sc["module"])
    return {"source": rel(mod.__file__), "daily": getattr(mod, sc["daily"]),
            "month_end_only": sorted(getattr(mod, sc["month_end_only"])),
            "restart": {"first_job": sc["restart_job"], "then_from": getattr(mod, sc["restart_from"])},
            "max_rc": {"default": cfg["default_max_rc"]} | getattr(mod, sc["max_rc"])}


def dataset_edges(datasets: list[dict], order: list[str]) -> list[dict]:
    """Producer -> consumer job pairs through a permanent dataset; 'when' from the daily-chain order: a consumer
    earlier in the chain than its producer reads the previous business day's data."""
    edges = []
    for d in datasets:
        writers = {a["job"] for a in d["access"] if a["access"] in WRITES}
        readers = {a["job"] for a in d["access"] if a["access"] in READS}
        for w in sorted(writers):
            for r in sorted(readers - {w}):
                same = (order.index(w) < order.index(r)) if w in order and r in order else None
                edges.append({"from": w, "to": r, "dsn": d["dsn"],
                              "when": {True: "same day", False: "next day", None: "outside the daily chain"}[same]})
    return edges


# ---------- rules ----------

def branches(tokens: list[cobolscan.Token]) -> list[dict]:
    """Split an IF sentence into branches: {condition, actions, line}. ELSE IF chains give one branch per IF; a
    final ELSE gives condition 'OTHERWISE'. An IF nested in a branch's actions stays in those actions, with the
    ELSE that belongs to it (COBOL: an ELSE pairs with the nearest unmatched IF)."""
    out, cur, mode, depth = [], None, None, 0
    for t in tokens:
        if mode == "act" and t.text == "IF":
            depth += 1
        elif t.text == "ELSE" and depth:
            depth -= 1
        elif t.text == "ELSE":
            mode = "else"
            continue
        elif t.text == "IF" and (cur is None or mode == "else"):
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


def is_control(condition: str, cfg: dict) -> bool:
    """Loop plumbing: every comparison in the condition tests an end-of-file flag."""
    parts = re.split(r"\b(?:AND|OR)\b", condition.replace("(", " ").replace(")", " "))
    return all(re.search(cfg["control_flag"], x) for x in parts)


def header_claims(p: cobolscan.Program, cfg: dict) -> list[str]:
    """Requirement ids named in the program's comments."""
    return sorted(set(re.findall(cfg["requirement_id"], " ".join(t for _, t in p.comments))))


def links(text: str, codes: dict[str, str], cfg: dict) -> list[str]:
    """Requirements derived from reason-code literals in the code itself."""
    return sorted({codes[c] for c in re.findall(rf"'({cfg['reason_code']})'", text) if c in codes})


def declared(text: str, cfg: dict) -> list[str]:
    """Requirements linked through field names declared in the app config (a human-made mapping)."""
    found = set()
    for pattern, req in cfg.get("declared_links", {}).items():
        found |= {m.expand(req) for m in re.finditer(pattern, text)}
    return sorted(found)


def is_rule_program(p: cobolscan.Program, cfg: dict) -> bool:
    return re.match(cfg.get("rule_programs", "$^"), p.name) is not None


def program_rules(p: cobolscan.Program, codes: dict[str, str], cfg: dict) -> list[dict]:
    """Every IF branch. category: rule (rule subprogram), decision (elsewhere), control (end-of-file loop logic)."""
    src, claims = rel(p.path), header_claims(p, cfg)
    rule_program = is_rule_program(p, cfg)
    out = []
    for para, s in p.procedure:
        if s.words[0] != "IF":
            continue
        for b in branches(s.tokens):
            text = b["condition"] + " " + b["actions"]
            category = "control" if is_control(b["condition"], cfg) else "rule" if rule_program else "decision"
            out.append({"program": p.name, "paragraph": para, "source": f"{src}:{b['line']}", "category": category,
                        "condition": b["condition"], "action": b["actions"], "tag": "fact",
                        "requirements": links(text, codes, cfg), "declared_requirements": declared(text, cfg),
                        "program_comment_claims": claims})
    return out


def statement(words: list[str], i: int) -> str:
    stop = next((j for j in range(i + 1, len(words)) if words[j] in VERBS), len(words))
    return " ".join(words[i:stop])


def computations(p: cobolscan.Program) -> list[dict]:
    """Data transformations: every COMPUTE, and ADD/SUBTRACT/DIVIDE/MULTIPLY with ROUNDED or GIVING."""
    out = []
    for para, s in p.procedure:
        w = s.words
        for i, k in enumerate(w):
            window = w[i + 1:i + 12]
            if k == "COMPUTE" or (k in ("ADD", "SUBTRACT", "DIVIDE", "MULTIPLY") and
                                  ("ROUNDED" in window or "GIVING" in window)):
                text = statement(w, i)
                out.append({"program": p.name, "paragraph": para, "source": f"{rel(p.path)}:{s.tokens[i].line}",
                            "statement": text, "rounded": "ROUNDED" in text.split(), "tag": "fact"})
    return out


def error_handling(p: cobolscan.Program) -> list[dict]:
    """I/O exception clauses (AT END, INVALID KEY) with the statements they run (to the end of the sentence)."""
    out = []
    for para, s in p.procedure:
        w = s.words
        for i in range(len(w) - 1):
            if (w[i], w[i + 1]) in (("AT", "END"), ("INVALID", "KEY")):
                verb = next((j for j in range(i, -1, -1) if w[j] in ("READ", "WRITE", "REWRITE", "START")), i)
                out.append({"program": p.name, "paragraph": para, "source": f"{rel(p.path)}:{s.tokens[i].line}",
                            "statement": " ".join(w[verb:i]), "clause": f"{w[i]} {w[i + 1]}",
                            "action": " ".join(w[i + 2:]), "tag": "fact"})
    return out


def comment_claims(p: cobolscan.Program, cfg: dict) -> list[dict]:
    return [{"program": p.name, "source": f"{rel(p.path)}:{n}", "text": t, "tag": "comment",
             "requirements": sorted(set(re.findall(cfg["requirement_id"], t)))}
            for n, t in p.comments if re.search(cfg["comment_claim"], t)]


def literals(p: cobolscan.Program, cfg: dict) -> list[dict]:
    """Numeric literals with a decimal point or >= 100 in procedure code of rule programs (limits, fees, days)."""
    if not is_rule_program(p, cfg):
        return []
    out = []
    for _, s in p.procedure:
        for t in s.tokens:
            if re.fullmatch(r"\d+(\.\d+)?", t.text) and ("." in t.text or int(t.text) >= 100):
                out.append({"program": p.name, "source": f"{rel(p.path)}:{t.line}", "value": t.text,
                            "context": s.text()[:160], "tag": "fact"})
    return out


# ---------- risks ----------

def reread_before(p: cobolscan.Program, index: int, fd: str) -> int | None:
    """Line of a READ of `fd` directly before procedure statement `index` (itself, or in a PERFORMed paragraph)."""
    para, _ = p.procedure[index]
    if index == 0 or p.procedure[index - 1][0] != para:
        return None
    prev = p.procedure[index - 1][1]
    if prev.words[0] == "READ" and prev.words[1:2] == [fd]:
        return prev.line
    if prev.words[0] == "PERFORM" and len(prev.words) == 2:
        for q, s in p.procedure:
            if q == prev.words[1] and s.words[:2] == ["READ", fd]:
                return s.line
    return None


def program_risks(p: cobolscan.Program, add) -> None:
    src = rel(p.path)
    updated = {o["file"] for o in p.opens if o["mode"] == "I-O"}
    for g in p.gotos:
        add("go-to", "low", f"{src}:{g['line']}", f"GO TO {g['target']} in {g['paragraph']}")
    for q in p.paragraphs:
        if q["end_line"] - q["line"] > 30:
            add("long-paragraph", "low", f"{src}:{q['line']}", f"{q['name']}: {q['end_line'] - q['line'] + 1} lines")
    for fd, f in p.files.items():
        if f["org"] == "DA-I":
            add("isam-interface", "medium", f"{src}:{f['line']}",
                f"{fd}: VSAM KSDS reached through the ISAM interface (DA-I); key {f.get('record_key')} must not "
                "start at byte 0" + ("; REWRITE updates only the record of the last READ" if fd in updated else ""))
    for i, (para, s) in enumerate(p.procedure):
        for k, w in enumerate(s.words[:-1]):
            if w != "REWRITE":
                continue
            rec, line = s.words[k + 1], s.tokens[k].line
            fd = p.fd_records.get(rec, rec)
            before = reread_before(p, i, fd) if k == 0 else None
            if before:
                add("rewrite-last-read", "low", f"{src}:{line}",
                    f"REWRITE {rec}: re-reads {fd} just before (line {before}); keep that READ when changing it")
            else:
                add("rewrite-last-read", "medium", f"{src}:{line}",
                    f"REWRITE {rec} in {para}: relies on the last READ of {fd} being the same key")
    for x in p.return_codes:
        add("return-code-contract", "medium", f"{src}:{x['line']}",
            f"RETURN-CODE {x['value']} in {x['paragraph']}: callers (JCL COND, scheduler) depend on it")
    for c in p.displays:
        add("display-output", "low", f"{src}:{c['line']}", "DISPLAY to SYSOUT: operator-visible text")


def risks(programs: dict, job_list: list[dict]) -> list[dict]:
    out = []

    def add(kind, severity, source, detail):
        out.append({"kind": kind, "severity": severity, "source": source, "detail": detail, "tag": "fact"})

    for p in programs.values():
        program_risks(p, add)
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


def coverage(rules: dict, interp: dict) -> list[dict]:
    """Requirement -> facts linking it (code or declared), comment claims and interpretations; empty = unlinked."""
    out = []
    for req in rules["requirement_ids"]:
        facts = sorted({d["source"] for d in rules["decisions"]
                        if req in d["requirements"] + d["declared_requirements"]})
        claims = sorted({c["source"] for c in rules["comment_claims"] if req in c["requirements"]})
        notes = sorted(e["id"] for e in interp.get("interpretations", []) if req in e.get("requirements", []))
        out.append({"requirement": req, "facts": facts, "comment_claims": claims, "interpretations": notes})
    return out


def build(cfg: dict) -> dict:
    app, requirements = config.REPO / cfg["sources"], config.REPO / cfg["requirements"]
    cfg = DEFAULTS | cfg
    programs, jobs = scan(app, cfg["folders"])
    text = requirements.read_text()
    codes = requirement_codes(text, cfg)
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
    rules = [r for p in programs.values() for r in program_rules(p, codes, cfg)]
    fl = flow(cfg)
    return {
        "inventory": {"application": rel(app), "requirements": rel(requirements),
                      "programs": progs, "copybooks": copybook_entries(app / cfg["folders"]["copybooks"], programs),
                      "jobs": job_list,
                      "datasets": datasets, "flow": fl, "dataset_edges": dataset_edges(datasets, fl.get("daily", []))},
        "rules": {"requirement_ids": requirement_ids(text, cfg), "requirement_codes": codes,
                  "decisions": [r | {"id": f"D{i:03d}"} for i, r in enumerate(rules, 1)],
                  "computations": [x for prog in programs.values() for x in computations(prog)],
                  "error_handling": [x for prog in programs.values() for x in error_handling(prog)],
                  "literals": [x for prog in programs.values() for x in literals(prog, cfg)],
                  "comment_claims": [c for prog in programs.values() for c in comment_claims(prog, cfg)]},
        "risks": risks(programs, job_list),
    }
