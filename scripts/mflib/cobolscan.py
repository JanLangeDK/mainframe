"""Deterministic scanner for the lab's COBOL-68 sources (fixed format): sentences with line numbers, data layouts
with byte offsets, files, paragraphs and procedure statements. Facts only: what the source text says."""
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class Token:
    text: str
    line: int
    col: int  # 1-based source column


@dataclass
class Sentence:
    tokens: list[Token]
    division: str
    section: str

    @property
    def words(self) -> list[str]:
        return [t.text for t in self.tokens]

    @property
    def line(self) -> int:
        return self.tokens[0].line

    @property
    def end_line(self) -> int:
        return self.tokens[-1].line

    def text(self) -> str:
        return " ".join(self.words)


def code_lines(text: str):
    """(line number, columns 8-72) for non-comment lines."""
    for n, raw in enumerate(text.splitlines(), 1):
        if raw[6:7] not in ("*", "/"):
            yield n, raw[7:72]


def comments(text: str) -> list[tuple[int, str]]:
    return [(n, raw[7:72].strip()) for n, raw in enumerate(text.splitlines(), 1) if raw[6:7] == "*"]


def tokens(text: str) -> list[Token]:
    """Words and quoted literals; a period followed by a blank ends a sentence and becomes the token '.'."""
    out = []
    for n, code in code_lines(text):
        i = 0
        while i < len(code):
            c = code[i]
            if c.isspace():
                i += 1
            elif c == "'":
                j = i + 1
                while j < len(code) and (code[j] != "'" or code[j + 1:j + 2] == "'"):
                    j += 2 if code[j] == "'" else 1  # '' inside a literal is one quote
                j = min(j + 1, len(code))
                out.append(Token(code[i:j], n, i + 8))
                i = j
            else:
                j = i
                while j < len(code) and not code[j].isspace() and code[j] != "'":
                    j += 1
                word = code[i:j]
                if word.endswith(".") and (j == len(code) or code[j].isspace()):
                    out.append(Token(word[:-1].rstrip(","), n, i + 8))
                    out.append(Token(".", n, j + 7))
                else:
                    out.append(Token(word.rstrip(","), n, i + 8))
                i = j
    return [t for t in out if t.text not in ("", ",")]


def sentences(text: str) -> list[Sentence]:
    """Split into sentences ending at '.', tracking division and section headers."""
    result, current, division, section = [], [], "", ""
    for t in tokens(text):
        if t.text != ".":
            current.append(t)
            continue
        if current:
            words = [x.text for x in current]
            if len(words) >= 2 and words[1] == "DIVISION":
                division, section = words[0], ""
            elif len(words) == 2 and words[1] == "SECTION":
                section = words[0]
            result.append(Sentence(current, division, section))
        current = []
    return result


# ---------- data layouts ----------

@dataclass
class Item:
    level: int
    name: str
    line: int
    source: str
    pic: str | None = None
    usage: str = "DISPLAY"
    occurs: int = 1
    redefines: str | None = None
    value: str | None = None
    conditions: list[tuple[str, str]] = field(default_factory=list)
    children: list["Item"] = field(default_factory=list)
    offset: int = 0
    size: int = 0

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()


def expand_pic(pic: str) -> str:
    return re.sub(r"(.)\((\d+)\)", lambda m: m[1] * int(m[2]), pic)


def elementary_size(pic: str, usage: str) -> int:
    p = expand_pic(pic)
    if usage == "COMP-3":
        return math.floor(p.count("9") / 2) + 1
    if usage == "COMP":
        digits = p.count("9")
        return 2 if digits <= 4 else 4 if digits <= 9 else 8
    return len([c for c in p if c not in "SVP"])  # CR / DB count as two positions


def parse_entry(s: Sentence, source: str) -> tuple[Item, str | None]:
    """One data description entry; returns (item, copy member) where copy member is set for `01 X COPY M`."""
    w = s.words
    item = Item(int(w[0]), w[1] if len(w) > 1 else "FILLER", s.line, source)
    copy = None
    i = 2
    while i < len(w):
        k = w[i]
        if k == "COPY":
            copy = w[i + 1]
            i += 2
        elif k == "REDEFINES":
            item.redefines = w[i + 1]
            i += 2
        elif k in ("PIC", "PICTURE"):
            i += 2 if w[i + 1] != "IS" else 3
            item.pic = w[i - 1]
        elif k in ("COMP-3", "COMPUTATIONAL-3"):
            item.usage, i = "COMP-3", i + 1
        elif k in ("COMP", "COMPUTATIONAL"):
            item.usage, i = "COMP", i + 1
        elif k == "OCCURS":
            item.occurs = int(w[i + 1])
            i += 3 if i + 2 < len(w) and w[i + 2] == "TIMES" else 2
        elif k in ("VALUE", "VALUES"):
            rest = w[i + 1:]
            if rest and rest[0] in ("IS", "ARE"):
                rest = rest[1:]
            item.value = " ".join(rest)
            break
        else:
            i += 1
    return item, copy


def build_layouts(entries: list[Item]) -> list[Item]:
    """Nest entries by level number (88s become conditions) and compute offsets and sizes."""
    roots, stack = [], []
    for e in entries:
        if e.level == 88:
            if stack:
                stack[-1].conditions.append((e.name, e.value or ""))
            continue
        while stack and stack[-1].level >= e.level:
            stack.pop()
        (stack[-1].children if stack else roots).append(e)
        stack.append(e)
    for r in roots:
        layout(r, 0)
    return roots


def layout(item: Item, offset: int) -> int:
    """Assign offsets; returns the item's total size (OCCURS included)."""
    item.offset = offset
    if item.children:
        pos, sizes = offset, {}
        for c in item.children:
            start = sizes[c.redefines][0] if c.redefines in sizes else pos
            n = layout(c, start)
            sizes[c.name] = (start, n)
            if not c.redefines:
                pos += n
        item.size = pos - offset
    else:
        item.size = elementary_size(item.pic, item.usage) if item.pic else 0
    return item.size * item.occurs


def data_entries(sents: list[Sentence], source: str, copylib: Path | None = None) -> list[tuple[str, Item]]:
    """(section, entry) for every data entry; `01 X COPY M.` is replaced by member M with its 01 renamed X.
    Copybooks have no division header, so their sentences have division ''."""
    out = []
    for s in sents:
        if s.division not in ("DATA", "") or not s.words[0].isdigit():
            continue
        item, copy = parse_entry(s, source)
        if copy and copylib:
            sub = copybook_entries(copylib / f"{copy}.cpy")
            if sub:
                sub[0].name, sub[0].line, sub[0].source = item.name, item.line, source
            out += [(s.section, e) for e in sub]
        else:
            out.append((s.section, item))
    return out


# ---------- program structure ----------

@dataclass
class Program:
    name: str
    path: str
    lines: int = 0
    copies: list[tuple[str, int]] = field(default_factory=list)            # (member, line)
    files: dict[str, dict] = field(default_factory=dict)                   # fd name -> {assign, dd, org, line}
    records: dict[str, list[Item]] = field(default_factory=dict)            # section -> layouts
    fd_records: dict[str, str] = field(default_factory=dict)                # record name -> fd name
    fd_sizes: dict[str, int] = field(default_factory=dict)                  # fd name -> RECORD CONTAINS n
    fd_blocking: dict[str, int] = field(default_factory=dict)               # fd name -> BLOCK CONTAINS n RECORDS
    opens: list[dict] = field(default_factory=list)                         # {file, mode, line}
    io: list[dict] = field(default_factory=list)                            # {verb, target, line}
    paragraphs: list[dict] = field(default_factory=list)                    # {name, line, end_line}
    performs: list[dict] = field(default_factory=list)                      # {paragraph, target, line, until}
    calls: list[dict] = field(default_factory=list)                         # {program, using, line}
    gotos: list[dict] = field(default_factory=list)
    return_codes: list[dict] = field(default_factory=list)                  # {value, line, paragraph}
    displays: list[dict] = field(default_factory=list)
    procedure: list[tuple[str, Sentence]] = field(default_factory=list)    # (paragraph, statement sentence)
    using: list[str] = field(default_factory=list)                          # PROCEDURE DIVISION USING
    comments: list[tuple[int, str]] = field(default_factory=list)


OPEN_MODES = ("INPUT", "OUTPUT", "I-O", "EXTEND")
IO_VERBS = ("READ", "WRITE", "REWRITE", "DELETE", "START")


def scan_program(path: Path, copylib: Path) -> Program:
    text = path.read_text()
    sents = sentences(text)
    i = next(i for i, s in enumerate(sents) if s.words[0] == "PROGRAM-ID")
    name = sents[i].words[1] if len(sents[i].words) > 1 else sents[i + 1].words[0]  # "PROGRAM-ID. X."
    prog = Program(name, str(path), len(text.splitlines()))
    prog.comments = comments(text)
    scan_environment(prog, sents)
    scan_data(prog, sents, path, copylib)
    scan_procedure(prog, sents)
    return prog


def scan_environment(prog: Program, sents: list[Sentence]) -> None:
    for s in sents:
        w = s.words
        if w[0] == "SELECT" and "ASSIGN" in w:
            assign = w[w.index("ASSIGN") + (2 if w[w.index("ASSIGN") + 1] == "TO" else 1)]
            parts = assign.split("-")
            entry = {"assign": assign, "dd": parts[-1], "org": "-".join(parts[:-1]), "line": s.line}
            for key in ("RECORD", "NOMINAL"):
                if key in w and "KEY" in w[w.index(key):]:
                    k = w.index(key)
                    entry[f"{key.lower()}_key"] = w[k + (3 if w[k + 2] == "IS" else 2)]
            prog.files[w[1]] = entry


def scan_data(prog: Program, sents: list[Sentence], path: Path, copylib: Path) -> None:
    current_fd = None
    for s in sents:
        if s.division != "DATA":
            continue
        w = s.words
        if w[0] == "FD":
            current_fd = w[1]
            for i in range(len(w) - 2):
                if w[i + 1] == "CONTAINS" and w[i] in ("RECORD", "BLOCK"):
                    target = prog.fd_sizes if w[i] == "RECORD" else prog.fd_blocking
                    target[w[1]] = int(w[i + 2])
        elif w[0] == "01" and s.section == "FILE" and current_fd:
            prog.fd_records[w[1]] = current_fd
        for i, k in enumerate(w):
            if k == "COPY" and i + 1 < len(w):
                prog.copies.append((w[i + 1], s.line))
    by_section: dict[str, list[Item]] = {}
    for section, item in data_entries(sents, path.name, copylib):
        by_section.setdefault(section, []).append(item)
    prog.records = {sec: build_layouts(items) for sec, items in by_section.items()}


def scan_procedure(prog: Program, sents: list[Sentence]) -> None:
    para = None
    for s in sents:
        if s.division != "PROCEDURE":
            continue
        w = s.words
        if w[0] == "PROCEDURE":
            if "USING" in w:
                prog.using = w[w.index("USING") + 1:]
            continue
        if len(w) == 1 and s.tokens[0].col < 12:
            para = {"name": w[0], "line": s.line, "end_line": s.line}
            prog.paragraphs.append(para)
            continue
        if para:
            para["end_line"] = s.end_line
        prog.procedure.append((para["name"] if para else "", s))
        scan_statements(prog, s, para["name"] if para else "")


def scan_statements(prog: Program, s: Sentence, para: str) -> None:
    w, t = s.words, s.tokens
    for i, k in enumerate(w):
        line = t[i].line
        nxt = w[i + 1] if i + 1 < len(w) else ""
        if k == "PERFORM":
            until = " ".join(w[w.index("UNTIL", i) + 1:]) if "UNTIL" in w[i:] else None
            prog.performs.append({"paragraph": para, "target": nxt, "line": line, "until": until})
        elif k == "CALL":
            using = []
            if i + 2 < len(w) and w[i + 2] == "USING":
                for x in w[i + 3:]:
                    if x in ("CALL", "IF", "ELSE", "MOVE", "PERFORM", "GO", "STOP"):
                        break
                    using.append(x)
            prog.calls.append({"program": nxt.strip("'"), "using": using, "line": line, "paragraph": para})
        elif k == "GO" and nxt == "TO":
            prog.gotos.append({"paragraph": para, "target": w[i + 2], "line": line})
        elif k == "OPEN":
            mode = None
            for x in w[i + 1:]:
                if x in OPEN_MODES:
                    mode = x
                elif x in ("OPEN", "READ", "MOVE", "PERFORM", "CLOSE", "IF", "ELSE", "CALL", "WRITE", "STOP"):
                    break
                elif mode and x in prog.files:
                    prog.opens.append({"file": x, "mode": mode, "line": line, "paragraph": para})
        elif k in IO_VERBS and nxt:
            prog.io.append({"verb": k, "target": nxt, "line": line, "paragraph": para})
        elif k == "MOVE" and i + 3 < len(w) and w[i + 2] == "TO" and w[i + 3] == "RETURN-CODE":
            prog.return_codes.append({"value": nxt, "line": line, "paragraph": para})
        elif k == "DISPLAY":
            prog.displays.append({"line": line, "paragraph": para})


def layout_rows(item: Item, depth: int = 0) -> list[dict]:
    """Flat rows for documentation and JSON: name, level, offset (0-based), size, pic, usage, occurs."""
    rows = [{"name": item.name, "level": item.level, "offset": item.offset, "size": item.size,
             "pic": item.pic, "usage": item.usage if item.pic else None, "occurs": item.occurs,
             "redefines": item.redefines, "conditions": item.conditions, "line": item.line,
             "source": item.source, "depth": depth}]
    for c in item.children:
        rows += layout_rows(c, depth + 1)
    return rows


def copybook_entries(path: Path) -> list[Item]:
    return [e for _, e in data_entries(sentences(path.read_text()), path.name)]


def scan_copybook(path: Path) -> list[Item]:
    return build_layouts(copybook_entries(path))
