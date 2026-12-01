"""
Builds docs/report/final/HAVEN-Final-Report.docx and .pdf in the department's prescribed
format (UIET Project-III report, Sample Sheets 1-4 and the General Instructions):

  A4; margins 35 mm left/right, 30 mm top/bottom; Times New Roman; body 12 pt, 1.5 lines,
  justified; captions 11 pt, single-spaced; "Chapter N" 16 pt bold, "N.M Title" 14 pt bold,
  "N.M.K. Title" 12 pt bold; figures/tables/equations numbered per chapter, figure captions
  below, table captions above; preliminary pages numbered i, ii, ... centred at the bottom;
  page 1 is the first page of Chapter 1.

The chapters are Markdown files in ../content/ (dialect described in ../README.md). Section
6.5 comes from content/06-5-testing.md: while that file is empty, four pages are reserved.

The PDF is made by Microsoft Word (docx -> pdf through COM). Page numbers in the table of
contents and the lists of figures and tables are Word PAGEREF fields; their stored values are
taken from the PDF and the document is rebuilt until they agree with the PDF.

Usage:  python docs/report/final/scripts/build_final.py
"""
from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from PIL import Image

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent
CONTENT = FINAL / "content"
BUILD = FINAL / ".build"
DOCX = FINAL / "HAVEN-Final-Report.docx"
PDF = FINAL / "HAVEN-Final-Report.pdf"
DOCX2PDF = FINAL.parent / "scripts" / "docx2pdf.ps1"
LOGO = FINAL / "assets" / "uiet_logo.png"

FONT = "Times New Roman"
MONO = "Consolas"
MM = 72 / 25.4
PAGE_W, PAGE_H = 595.3, 841.9
MARGIN_LR, MARGIN_TB = 35 * MM, 30 * MM
TEXT_W = PAGE_W - 2 * MARGIN_LR  # 396.9 pt
TEXT_H = PAGE_H - 2 * MARGIN_TB  # 671.8 pt

TITLE = "HAVEN: Hostel Access and Visitor Entry Network"
STUDENTS = [
    ("Naeva Setia", "UE238059"),
    ("Pankhuri Bhatia", "UE238068"),
    ("Keerat Punia", "UE238044"),
    ("Aarush Bhandari", "UE238001"),
]
SUPERVISOR = "Dr. Raj Kumari"
DESIGNATION = "[TO FILL: supervisor's designation]"
SESSION = "July-Dec 2026"

# The chapter titles, in the order of Sample Sheet 2.
CH6_PARTS = ["Requirement Gathering", "Feasibility Study", "Design: Use Case Diagrams and Flowcharts",
             "Implementation", "Testing", "Maintenance"]
RESERVED_PAGES = 4
RESERVED_NOTE = "[Reserved for testing and user feedback — to be added]"

# --------------------------------------------------------------------------- low-level helpers


def set_font(run, size=12, bold=None, italic=None, font=FONT, color=None):
    run.font.name = font
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(a), font)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def fmt(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=6, line=1.5, keep=False, together=False):
    pf = p.paragraph_format
    p.alignment = align
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.keep_with_next = keep
    pf.keep_together = together
    pf.widow_control = True
    return p


INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[TO FILL:[^\]]*\])")


def add_inline(p, text, size=12, bold=False, italic=False):
    """**bold**, *italic*, `code` and [TO FILL: ...] (yellow highlight)."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            set_font(p.add_run(part[2:-2]), size, bold=True, italic=italic)
        elif part.startswith("*") and len(part) > 2:
            set_font(p.add_run(part[1:-1]), size, bold=bold, italic=True)
        elif part.startswith("`"):
            set_font(p.add_run(part[1:-1]), size - 1, bold=bold, font=MONO)
        elif part.startswith("[TO FILL"):
            r = set_font(p.add_run(part), size, bold=True)
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        else:
            set_font(p.add_run(part), size, bold=bold, italic=italic)


_bm_id = [100]


def bookmark(p, name):
    """Wraps the paragraph's content in a bookmark (target of PAGEREF fields)."""
    _bm_id[0] += 1
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(_bm_id[0]))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(_bm_id[0]))
    ppr = p._p.pPr
    if ppr is not None:
        ppr.addnext(start)
    else:
        p._p.insert(0, start)
    p._p.append(end)


def field(p, instr, cached, size=12, bold=False):
    """A simple field run: { instr } showing `cached` until Word updates it."""
    def r():
        run = p.add_run()
        set_font(run, size, bold=bold)
        return run
    r()._element.append(_fld("begin"))
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r()._element.append(it)
    r()._element.append(_fld("separate"))
    set_font(p.add_run(str(cached)), size, bold=bold)
    r()._element.append(_fld("end"))


def _fld(kind):
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), kind)
    return el


def page_field_footer(section, fmt_code, start):
    sp = section._sectPr
    pg = sp.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sp.append(pg)
    if fmt_code:
        pg.set(qn("w:fmt"), fmt_code)
    pg.set(qn("w:start"), str(start))
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(p, "PAGE", 1, size=12)


def cell_shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def no_borders(table):
    tblpr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblpr.append(b)


def grid_widths(table, widths):
    table.autofit = False
    for gc, w in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 20)))
    for row in table.rows:
        for c, w in zip(row.cells, widths):
            c.width = Pt(w)


def row_flags(row, header=False):
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))
    if header:
        trpr.append(OxmlElement("w:tblHeader"))


# --------------------------------------------------------------------------- equations (OMML)

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def m(tag, *children, **attrs):
    el = OxmlElement(f"m:{tag}")
    for k, v in attrs.items():
        el.set(qn(f"m:{k}"), v)
    for c in children:
        el.append(c)
    return el


def mr(text, italic=False):
    """A math run in Times New Roman (upright unless italic=True)."""
    r = m("r")
    rpr = m("rPr")
    if not italic:
        rpr.append(m("sty", val="p"))
    r.append(rpr)
    wrpr = OxmlElement("w:rPr")
    f = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        f.set(qn(a), "Cambria Math")
    wrpr.append(f)
    r.append(wrpr)
    t = m("t", )
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    return r


def v(name):
    return mr(name, italic=True)


def e(*xs):
    return m("e", *xs)


def frac(num, den):
    return m("f", m("num", *num), m("den", *den))


def sup(base, s):
    return m("sSup", e(*base), m("sup", *s))


def sub(base, s):
    return m("sSub", e(*base), m("sub", *s))


def sqrt(*x):
    return m("rad", m("radPr", m("degHide", val="1")), m("deg"), e(*x))


def paren(*x, beg="(", end=")"):
    return m("d", m("dPr", m("begChr", val=beg), m("endChr", val=end)), e(*x))


def func(name, *arg):
    return m("func", m("fName", mr(name)), e(*arg))


EQUATIONS = {
    # T = floor(t / 10 s)
    "step": lambda: [v("T"), mr(" = "), paren(frac([v("t")], [mr("10 s")]), beg="⌊", end="⌋")],
    # MAC = first 80 bits of HMAC-SHA256(K_g, "HVG1|" || g || "|" || T)
    "mac": lambda: [mr("MAC"), mr(" = "), sub([mr("Trunc")], [mr("80")]),
                    paren(mr("HMAC-SHA256"), paren(sub([v("K")], [v("g")]), mr(", “HVG1|” ∥ "), v("g"),
                                                    mr(" ∥ “|” ∥ "), v("T")))],
    # accept  <=>  -1 <= T_server - T_code <= 2
    "age": lambda: [mr("accept  ⇔  −1 ≤ "), sub([v("T")], [mr("server")]), mr(" − "),
                    sub([v("T")], [mr("code")]), mr(" ≤ 2")],
    # a = sin^2(dphi/2) + cos phi1 cos phi2 sin^2(dlambda/2)
    "hav": lambda: [v("a"), mr(" = "), func("sin²", paren(frac([mr("Δ"), v("φ")], [mr("2")]))),
                    mr(" + "), func("cos", sub([v("φ")], [mr("1")])), mr(" "),
                    func("cos", sub([v("φ")], [mr("2")])), mr(" "),
                    func("sin²", paren(frac([mr("Δ"), v("λ")], [mr("2")])))],
    # d = 2R arcsin(min(1, sqrt(a)))
    "dist": lambda: [v("d"), mr(" = 2"), v("R"), mr(" "), func("arcsin", paren(func("min", paren(mr("1, "), sqrt(v("a")))))),
                     mr(",   "), v("R"), mr(" = 6 371 000 m")],
    # gps_ok = (age <= 60 s) AND (accuracy <= 75 m) AND (d <= r)
    "gpsok": lambda: [mr("GPS ok  ⇔  "), paren(sub([v("t")], [mr("fix")]), mr(" ≤ 60 s")), mr(" ∧ "),
                      paren(v("acc"), mr(" ≤ 75 m")), mr(" ∧ "), paren(v("d"), mr(" ≤ "), v("r"))],
    # h = HMAC-SHA256(pepper, phone || "|" || code)
    "otp": lambda: [v("h"), mr(" = HMAC-SHA256"), paren(mr("pepper, phone ∥ “|” ∥ code"))],
    # overstay <=> now >= window_end + grace
    "overstay": lambda: [mr("overstay  ⇔  "), sub([v("t")], [mr("now")]), mr(" ≥ "),
                         sub([v("t")], [mr("end")]), mr(" + 15 min")],
    # 2^80 possibilities
    "guess": lambda: [v("P"), mr(" = "), frac([v("n")], [sup([mr("2")], [mr("80")])]), mr(" ≈ "), v("n"),
                      mr(" × 8.3 × "), sup([mr("10")], [mr("−25")])],
}

# --------------------------------------------------------------------------- content parsing


class Block:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)


LABEL = re.compile(r"\{#((?:fig|tab|eq):[\w-]+)\}")


def parse_file(path: Path) -> list[Block]:
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[Block] = []
    i = 0
    para: list[str] = []

    def flush():
        if para:
            out.append(Block("p", text=" ".join(s.strip() for s in para)))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("<!--"):
            flush()
            while "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if not s:
            flush()
            i += 1
            continue
        if s.startswith("# "):
            flush()
            out.append(Block("chapter", title=s[2:].strip()))
        elif s.startswith("## "):
            flush()
            out.append(Block("h2", title=s[3:].strip()))
        elif s.startswith("### "):
            flush()
            out.append(Block("h3", title=s[4:].strip()))
        elif s.startswith("```"):
            flush()
            title = s[3:].strip()
            title = title.split("—", 1)[1].strip() if "—" in title else ""
            code = []
            i += 1
            while not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append(Block("code", lines=code, title=title))
        elif s.startswith(":::table"):
            flush()
            head = s[len(":::table"):].strip()
            label = LABEL.search(head)
            head = LABEL.sub("", head).strip()
            parts = [x.strip() for x in head.split("|")]
            caption, opts = parts[0], dict(x.split("=", 1) for x in parts[1:] if "=" in x)
            rows = []
            i += 1
            while lines[i].strip() != ":::":
                r = lines[i].strip()
                if r.startswith("|"):
                    rows.append([c.strip() for c in r.strip("|").split("|")])
                i += 1
            out.append(Block("table", caption=caption, rows=rows, label=label.group(1) if label else None, opts=opts))
        elif s.startswith("@figure ") or s.startswith("@phones ") or s.startswith("@eq ") or s.startswith("@"):
            flush()
            label = LABEL.search(s)
            body = LABEL.sub("", s).strip()
            cmd, _, rest = body.partition(" ")
            if cmd == "@figure":
                parts = [x.strip() for x in rest.split("|")]
                opts = dict(x.split("=", 1) for x in parts[2:] if "=" in x)
                out.append(Block("figure", path=parts[0], caption=parts[1], label=label.group(1) if label else None, opts=opts))
            elif cmd == "@phones":
                # @phones path | caption {#fig:a} || path | caption {#fig:b}
                items = []
                for chunk in s[len("@phones "):].split("||"):
                    lab = LABEL.search(chunk)
                    parts = [x.strip() for x in LABEL.sub("", chunk).split("|")]
                    items.append((parts[0], parts[1], lab.group(1) if lab else None))
                out.append(Block("phones", items=items))
            elif cmd == "@eq":
                out.append(Block("eq", name=rest.strip(), label=label.group(1) if label else None))
            elif cmd == "@pagebreak":
                out.append(Block("pagebreak"))
            else:
                raise SystemExit(f"{path.name}: unknown directive {cmd}")
        elif re.match(r"^[-*] ", s):
            flush()
            items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                item = lines[i].strip()[2:]
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^\s*[-*] ", lines[i]):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(item)
            out.append(Block("bullets", items=items))
            continue
        elif re.match(r"^\d+\. ", s):
            flush()
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                item = re.sub(r"^\d+\. ", "", lines[i].strip())
                i += 1
                while i < len(lines) and lines[i].startswith("   ") and lines[i].strip():
                    item += " " + lines[i].strip()
                    i += 1
                items.append(item)
            out.append(Block("numbers", items=items))
            continue
        else:
            para.append(s)
        i += 1
    flush()
    return out


def load_content():
    """All content blocks in order; 06-5-testing.md becomes section 6.5 (reserved if empty)."""
    blocks: list[Block] = []
    for f in sorted(CONTENT.glob("*.md")):
        if f.name.startswith("09-bibliography"):
            parsed = parse_file(f)
            blocks += [b for b in parsed if b.kind == "chapter"]
            items = [it for b in parsed if b.kind == "bullets" for it in b.items]
            refs = []
            for it in items:
                m_ = re.match(r"\[@([\w-]+)\]\s*(.*)", it)
                if not m_:
                    raise SystemExit(f"bad bibliography line: {it}")
                refs.append((m_.group(1), m_.group(2)))
            blocks.append(Block("refs", items=refs))
            continue
        if f.name == "06-5-testing.md":
            body = f.read_text(encoding="utf-8").strip()
            blocks.append(Block("h2", title="Testing", newpage=True))
            if body:
                blocks += parse_file(f)
                blocks.append(Block("pagebreak_soft"))
            else:
                blocks.append(Block("reserved"))
            continue
        blocks += parse_file(f)
    return blocks


def cite_order(blocks):
    """IEEE order: references are numbered in order of first citation ([@key] in the text)."""
    order: dict[str, int] = {}
    for b in blocks:
        texts = []
        if b.kind == "p":
            texts = [b.text]
        elif b.kind in ("bullets", "numbers"):
            texts = b.items
        elif b.kind == "table":
            texts = [b.caption] + [c for r in b.rows for c in r]
        elif b.kind in ("figure",):
            texts = [b.caption]
        for t in texts:
            for key in re.findall(r"\[@([\w-]+)\]", t):
                order.setdefault(key, len(order) + 1)
    known = [k for b in blocks if b.kind == "refs" for k, _ in b.items]
    for key in order:
        if key not in known:
            raise SystemExit(f"cited but not in the bibliography: {key}")
    for key in known:
        order.setdefault(key, len(order) + 1)
    return order


def number(blocks):
    """Assigns chapter-wise numbers; returns label -> display text."""
    labels = {}
    ch = sec = sub_ = fig = tab = eq = 0
    for b in blocks:
        if b.kind == "chapter":
            ch += 1
            sec = sub_ = fig = tab = eq = 0
            b.num = ch
        elif b.kind == "h2":
            sec += 1
            sub_ = 0
            b.num = f"{ch}.{sec}"
        elif b.kind == "h3":
            sub_ += 1
            b.num = f"{ch}.{sec}.{sub_}."
        elif b.kind == "figure":
            fig += 1
            b.num = f"{ch}.{fig}"
            if b.label:
                labels[b.label] = f"Fig. {b.num}"
        elif b.kind == "phones":
            b.nums = []
            for _, _, lab in b.items:
                fig += 1
                b.nums.append(f"{ch}.{fig}")
                if lab:
                    labels[lab] = f"Fig. {ch}.{fig}"
        elif b.kind == "table":
            tab += 1
            b.num = f"{ch}.{tab}"
            if b.label:
                labels[b.label] = f"Table {b.num}"
        elif b.kind == "eq":
            eq += 1
            b.num = f"{ch}.{eq}"
            if b.label:
                labels[b.label] = f"Eq. {b.num}"
    return labels


# --------------------------------------------------------------------------- the report


class Report:
    def __init__(self, pages: dict):
        self.pages = pages  # bookmark -> printed page number (from the previous PDF)
        self.doc = Document()
        self.figures: list[tuple[str, str, str]] = []  # (bookmark, number, caption)
        self.tables: list[tuple[str, str, str]] = []
        self.chapters: list[tuple[int, str]] = []
        self.labels: dict[str, str] = {}
        self.cites: dict[str, int] = {}
        self.spacers: set = set()
        self.fill: list[str] = []
        self._setup()

    def pg(self, name, default="0"):
        return self.pages.get(name, default)

    # ---- styles and page setup
    def _setup(self):
        d = self.doc
        s = d.sections[0]
        s.page_width, s.page_height = Pt(PAGE_W), Pt(PAGE_H)
        s.left_margin = s.right_margin = Pt(MARGIN_LR)
        s.top_margin = s.bottom_margin = Pt(MARGIN_TB)
        s.footer_distance = Pt(36)
        s.header_distance = Pt(36)
        normal = d.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(12)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
            st = d.styles[name]
            st.font.name = FONT
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.italic = False
            st.font.color.rgb = RGBColor(0, 0, 0)
            rf = st.element.rPr.find(qn("w:rFonts"))
            for a in list(rf.attrib):
                del rf.attrib[a]
            for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rf.set(qn(a), FONT)
        for name in ("List Bullet",):
            st = d.styles[name]
            st.font.name = FONT
            st.font.size = Pt(12)
        core = d.core_properties
        core.title = TITLE
        core.author = "Naeva Setia, Pankhuri Bhatia, Keerat Punia, Aarush Bhandari"
        core.subject = "Project-III Report, B.E. (Information Technology), UIET, Panjab University"

    # ---- generic blocks
    def para(self, text, size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=6, line=1.5, keep=False, bold=False, italic=False):
        p = self.doc.add_paragraph()
        add_inline(p, self.refs(text), size, bold=bold, italic=italic)
        fmt(p, align, before, after, line, keep)
        self._note_fill(text)
        return p

    def _note_fill(self, text):
        for m_ in re.finditer(r"\[TO FILL:[^\]]*\]", text):
            self.fill.append(m_.group(0))

    def refs(self, text):
        def rep(m_):
            key = m_.group(1)
            if key not in self.labels:
                raise SystemExit(f"unknown reference [[{key}]]")
            return self.labels[key]
        text = re.sub(r"\[@([\w-]+)\]", lambda m_: f"[{self.cites[m_.group(1)]}]", text)
        return re.sub(r"\[\[((?:fig|tab|eq):[\w-]+)\]\]", rep, text)

    def page_break(self):
        p = self.doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)
        fmt(p, after=0, line=1.0)
        return p

    # ---- title page (Sample Sheet 1)
    def title_page(self):
        d = self.doc

        def line(text, size, bold=False, italic=False, after=0, before=0, sup_th=False):
            p = d.add_paragraph()
            if sup_th:
                set_font(p.add_run("Semester: 7"), size, bold=bold)
                r = set_font(p.add_run("th"), size, bold=bold)
                r.font.superscript = True
            else:
                set_font(p.add_run(text), size, bold=bold, italic=italic)
            fmt(p, WD_ALIGN_PARAGRAPH.CENTER, before, after, 1.15)
            return p

        line("PROJECT-III REPORT", 16, bold=True, before=6)
        line("ON", 16, bold=True)
        line(TITLE.upper(), 16, bold=True, after=34)
        line("SUBMITTED IN PARTIAL FULFILMENT OF THE REQUIREMENT FOR THE", 12, italic=True)
        line("AWARD OF THE DEGREE OF", 12, italic=True, after=26)
        line("BACHELOR OF ENGINEERING", 12, bold=True)
        line("(INFORMATION TECHNOLOGY)", 12, bold=True)
        line("", 12, bold=True, sup_th=True, after=34)
        p = d.add_paragraph()
        if LOGO.exists():
            p.add_run().add_picture(str(LOGO), width=Pt(118))
        else:
            set_font(p.add_run("[UIET LOGO: place docs/report/final/assets/uiet_logo.png]"), 12, bold=True)
            p.runs[0].font.highlight_color = WD_COLOR_INDEX.YELLOW
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 0, 40, 1.0)

        t = d.add_table(rows=1, cols=2)
        no_borders(t)
        grid_widths(t, [TEXT_W * 0.45, TEXT_W * 0.55])
        left, right = t.rows[0].cells
        lp = left.paragraphs[0]
        set_font(lp.add_run("Supervisor"), 12, bold=True)
        fmt(lp, WD_ALIGN_PARAGRAPH.LEFT, 0, 2, 1.15)
        for text in (SUPERVISOR, DESIGNATION):
            q = left.add_paragraph()
            add_inline(q, text, 11)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.15)
        self._note_fill(DESIGNATION)
        rp = right.paragraphs[0]
        set_font(rp.add_run("Submitted By:"), 12, bold=True)
        fmt(rp, WD_ALIGN_PARAGRAPH.LEFT, 0, 2, 1.15)
        for name, roll in STUDENTS:
            q = right.add_paragraph()
            set_font(q.add_run(f"{name} ({roll})"), 11)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.15)
        right.paragraphs[0].paragraph_format.left_indent = Pt(52)
        for q in right.paragraphs[1:]:
            q.paragraph_format.left_indent = Pt(52)

        first = True
        for text in ("To", "Department of Information Technology", "University Institute of Engineering and Technology",
                     "Panjab University, Chandigarh", f"Session: {SESSION}"):
            q = d.add_paragraph()
            set_font(q.add_run(text), 11)
            fmt(q, WD_ALIGN_PARAGRAPH.CENTER, 70 if first else 0, 0, 1.15)
            first = False

    # ---- preliminary pages
    def prelim_heading(self, text, bm):
        p = self.doc.add_paragraph()
        set_font(p.add_run(text), 14, bold=True)
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 0, 24, 1.15)
        bookmark(p, bm)
        return p

    def declaration(self):
        self.prelim_heading("DECLARATION BY THE STUDENT(S)", "pre_declaration")
        p = self.doc.add_paragraph()
        for text, bold in (
            (f"We hereby declare that the project titled “{TITLE}” submitted in partial fulfillment of the "
             "requirements for the award of the degree of ", False),
            ("Bachelor of Engineering in Information Technology", True),
            (" is our original work carried out under the supervision of ", False),
            (SUPERVISOR, True),
            (". We further declare that this project has not been submitted, either in part or in full, for the award "
             "of any other degree, diploma, or qualification to this or any other university/institution. Wherever "
             "reference has been made to the work of others, due acknowledgement has been given in the project report.", False),
        ):
            set_font(p.add_run(text), 12, bold=bold)
        fmt(p, after=24)
        t = self.doc.add_table(rows=1 + len(STUDENTS), cols=3)
        no_borders(t)
        widths = [TEXT_W * 0.30, TEXT_W * 0.30, TEXT_W * 0.40]
        grid_widths(t, widths)
        for c, h in enumerate(("Signature", "Name & Roll No.", "Programme & Institute")):
            cp = t.rows[0].cells[c].paragraphs[0]
            set_font(cp.add_run(h), 11, bold=True)
            fmt(cp, WD_ALIGN_PARAGRAPH.CENTER, 0, 4, 1.0)
        for r, (name, roll) in enumerate(STUDENTS, 1):
            row = t.rows[r]
            row.height = Pt(46)
            row_flags(row)
            cp = row.cells[1].paragraphs[0]
            set_font(cp.add_run(name), 11, bold=True)
            fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 6, 0, 1.0)
            q = row.cells[1].add_paragraph()
            set_font(q.add_run(f"Roll No.: {roll}"), 11)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.0)
            cp = row.cells[2].paragraphs[0]
            set_font(cp.add_run("B.E. (Information Technology)"), 11)
            fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 6, 0, 1.0)
            q = row.cells[2].add_paragraph()
            set_font(q.add_run("UIET, Panjab University, Chandigarh"), 11)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.0)
            for c in row.cells:
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        self.date_place(before=60)

    def date_place(self, before):
        p = self.doc.add_paragraph()
        set_font(p.add_run("Date: "), 12, bold=True)
        set_font(p.add_run("______________________"), 12)
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, before, 6, 1.5)
        p = self.doc.add_paragraph()
        set_font(p.add_run("Place: "), 12, bold=True)
        set_font(p.add_run("Chandigarh"), 12)
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.5)

    def certificate(self):
        self.page_break()
        self.prelim_heading("CERTIFICATE BY THE SUPERVISOR(S)", "pre_certificate")
        p = self.doc.add_paragraph()
        for text, bold in (
            (f"This is to certify that the project titled “{TITLE}” submitted in partial fulfillment of the "
             "requirements for the award of the degree of ", False),
            ("Bachelor of Engineering in Information Technology, University Institute of Engineering and Technology "
             "(UIET), Panjab University, Chandigarh", True),
            (", has been carried out by:", False),
        ):
            set_font(p.add_run(text), 12, bold=bold)
        fmt(p, after=4)
        for name, roll in STUDENTS:
            q = self.doc.add_paragraph(style="List Bullet")
            set_font(q.add_run(f"Mr./Ms. {name} (Roll No. {roll})"), 11)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.5)
        p = self.doc.add_paragraph()
        set_font(p.add_run(f"under my/our supervision and guidance during the academic session {SESSION}."), 12)
        fmt(p, before=4, after=4)
        p = self.doc.add_paragraph()
        set_font(p.add_run(
            "To the best of my/our knowledge and belief, the work presented in this project report is original and "
            "authentic, and has not been submitted, either in part or in full, for the award of any other degree, "
            "diploma, or qualification to this or any other university/institution."), 12)
        fmt(p, after=6)
        p = self.doc.add_paragraph()
        set_font(p.add_run("(Signature of Supervisor)"), 12, bold=True)
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 64, 4, 1.5)
        for label, value in (("Name of Supervisor: ", SUPERVISOR), ("Designation: ", DESIGNATION)):
            q = self.doc.add_paragraph()
            set_font(q.add_run(label), 12, bold=True)
            add_inline(q, value, 12)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.5)
        for text in ("Department of Information Technology", "UIET, Panjab University, Chandigarh"):
            q = self.doc.add_paragraph()
            set_font(q.add_run(text), 12)
            fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 0, 1.5)
        self.date_place(before=24)

    def acknowledgement(self, blocks):
        self.page_break()
        self.prelim_heading("ACKNOWLEDGEMENT", "pre_ack")
        for b in blocks:
            if b.kind == "p":
                self.para(b.text, after=10)
        p = self.doc.add_paragraph()
        fmt(p, WD_ALIGN_PARAGRAPH.RIGHT, 30, 0, 1.3)
        for i, (name, roll) in enumerate(STUDENTS):
            r = set_font(p.add_run(f"{name} ({roll})"), 12)
            if i < len(STUDENTS) - 1:
                r.add_break()

    def contents(self, chapters):
        """Table of Contents (Sample Sheet 2): bordered S.No / Content / Page No."""
        self.page_break()
        p = self.doc.add_paragraph()
        set_font(p.add_run("Table of Contents"), 12)
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 0, 8, 1.0)
        bookmark(p, "pre_toc")
        rows = [("", "Declaration signed by the student", "pre_declaration", None),
                ("", "Certificate signed by the Supervisor", "pre_certificate", None),
                ("", "Acknowledgement", "pre_ack", None),
                ("", "List of Figures", "pre_lof", None),
                ("", "List of Tables", "pre_lot", None)]
        for n, title in chapters:
            rows.append((f"{n}.", title, f"ch{n}_start", f"ch{n}_end"))
        t = self.doc.add_table(rows=1 + len(rows), cols=3)
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [50, 255, 85]
        grid_widths(t, widths)
        for c, h in enumerate(("S.No", "Content", "Page No.")):
            cp = t.rows[0].cells[c].paragraphs[0]
            set_font(cp.add_run(h), 12, bold=True)
            fmt(cp, WD_ALIGN_PARAGRAPH.CENTER, 3, 3, 1.0)
        for r, (sno, title, start, end) in enumerate(rows, 1):
            cells = t.rows[r].cells
            row_flags(t.rows[r])
            cp = cells[0].paragraphs[0]
            set_font(cp.add_run(sno), 12)
            fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 3, 3, 1.0)
            cp = cells[1].paragraphs[0]
            set_font(cp.add_run(title), 12)
            fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 3, 3, 1.0)
            if sno == "6.":
                for part in CH6_PARTS:
                    q = cells[1].add_paragraph(style="List Bullet")
                    set_font(q.add_run(part), 12)
                    fmt(q, WD_ALIGN_PARAGRAPH.LEFT, 0, 2, 1.0)
            cp = cells[2].paragraphs[0]
            fmt(cp, WD_ALIGN_PARAGRAPH.LEFT, 3, 3, 1.0)
            field(cp, f"PAGEREF {start} \\h", self.pg(start))
            if end and self.pg(end) != self.pg(start):
                set_font(cp.add_run("–"), 12)
                field(cp, f"PAGEREF {end} \\h", self.pg(end))

    def list_of(self, title, bm, items, prefix):
        self.page_break()
        self.prelim_heading(title, bm)
        for mark, num, caption in items:
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Pt(62)
            pf.first_line_indent = Pt(-62)
            pf.tab_stops.add_tab_stop(Pt(62))
            pf.tab_stops.add_tab_stop(Pt(TEXT_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            set_font(p.add_run(f"{prefix} {num}\t"), 12)
            add_inline(p, caption, 12)
            set_font(p.add_run("\t"), 12)
            field(p, f"PAGEREF {mark} \\h", self.pg(mark))
            fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 5, 1.0)

    # ---- chapter content
    def chapter(self, b):
        p = self.doc.add_paragraph(style="Heading 1")
        set_font(p.add_run(f"Chapter {b.num}"), 16, bold=True).add_break()
        set_font(p.add_run(b.title), 16, bold=True)
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 0, 18, 1.15, keep=True)
        p.paragraph_format.page_break_before = b.num > 1
        bookmark(p, f"ch{b.num}_start")
        self.chapters.append((b.num, b.title))

    def heading(self, b, level):
        p = self.doc.add_paragraph(style=f"Heading {level}")
        set_font(p.add_run(f"{b.num} {b.title}"), 14 if level == 2 else 12, bold=True)
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 12 if level == 2 else 8, 6, 1.15, keep=True)
        if getattr(b, "newpage", False):
            p.paragraph_format.page_break_before = True
        bookmark(p, "sec_" + b.num.rstrip(".").replace(".", "_"))
        return p

    def bullets(self, items):
        for i, t in enumerate(items):
            p = self.doc.add_paragraph(style="List Bullet")
            add_inline(p, self.refs(t), 12)
            fmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 2 if i < len(items) - 1 else 6, 1.5)
            self._note_fill(t)

    def numbers(self, items):
        for i, t in enumerate(items, 1):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Pt(22)
            pf.first_line_indent = Pt(-22)
            pf.tab_stops.add_tab_stop(Pt(22))
            set_font(p.add_run(f"{i}.\t"), 12)
            add_inline(p, self.refs(t), 12)
            fmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 2 if i < len(items) else 6, 1.5)
            self._note_fill(t)

    def caption(self, container_p, kind, num, text, mark):
        p = container_p
        set_font(p.add_run(f"{kind} {num}: "), 11, bold=True)
        add_inline(p, self.refs(text), 11)
        bookmark(p, mark)

    def table(self, b):
        rows = b.rows
        size = float(b.opts.get("size", 10.5))
        rel = [float(x) for x in b.opts.get("widths", ",".join(["1"] * len(rows[0]))).split(",")]
        widths = [TEXT_W * w / sum(rel) for w in rel]
        mark = "tab_" + b.num.replace(".", "_")
        p = self.doc.add_paragraph()
        self.caption(p, "Table", b.num, b.caption, mark)
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 6, 4, 1.0, keep=True)
        self.tables.append((mark, b.num, b.caption))
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        grid_widths(t, widths)
        together = len(rows) <= 12 and b.opts.get("split") != "yes"
        for r, values in enumerate(rows):
            row = t.rows[r]
            row_flags(row, header=r == 0)
            for c, val in enumerate(values):
                cell = row.cells[c]
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                cp = cell.paragraphs[0]
                if r == 0:
                    set_font(cp.add_run(val), size, bold=True)
                    cell_shade(cell, "DBEAFE")
                    a = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    add_inline(cp, self.refs(val), size)
                    self._note_fill(val)
                    a = WD_ALIGN_PARAGRAPH.CENTER if b.opts.get("center") == str(c) else WD_ALIGN_PARAGRAPH.LEFT
                fmt(cp, a, 1.5, 1.5, 1.0, keep=together and r < len(rows) - 1)
        self.spacer(4)

    def figure(self, b):
        src = FINAL / b.path
        if not src.exists():
            raise SystemExit(f"missing figure {src}")
        img = src
        with Image.open(src) as im:
            w_px, h_px = im.size
            if b.opts.get("rotate"):
                img = BUILD / f"rot-{src.stem}.png"
                im.rotate(90, expand=True).save(img)
                w_px, h_px = h_px, w_px
        max_w = float(b.opts.get("w", TEXT_W))
        max_h = float(b.opts.get("h", TEXT_H - 60))
        width = min(max_w, max_h * w_px / h_px)
        p = self.doc.add_paragraph()
        p.add_run().add_picture(str(img), width=Pt(width))
        fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 6, 2, 1.0, keep=True)
        mark = "fig_" + b.num.replace(".", "_")
        c = self.doc.add_paragraph()
        self.caption(c, "Fig.", b.num, b.caption, mark)
        fmt(c, WD_ALIGN_PARAGRAPH.CENTER, 2, 10, 1.0)
        self.figures.append((mark, b.num, b.caption))

    def phones(self, b):
        n = len(b.items)
        col = TEXT_W / n
        t = self.doc.add_table(rows=1, cols=n)
        no_borders(t)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        grid_widths(t, [col] * n)
        row_flags(t.rows[0])
        for i, ((path, caption, _), num) in enumerate(zip(b.items, b.nums)):
            cell = t.rows[0].cells[i]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            src = FINAL / path
            with Image.open(src) as im:
                ratio = im.size[1] / im.size[0]
            width = min(col - 12, 340 / ratio)
            p = cell.paragraphs[0]
            p.add_run().add_picture(str(src), width=Pt(width))
            self._frame(p)
            fmt(p, WD_ALIGN_PARAGRAPH.CENTER, 4, 4, 1.0, keep=True)
            cp = cell.add_paragraph()
            mark = "fig_" + num.replace(".", "_")
            self.caption(cp, "Fig.", num, caption, mark)
            fmt(cp, WD_ALIGN_PARAGRAPH.CENTER, 0, 4, 1.0)
            self.figures.append((mark, num, caption))
        self.spacer(2)

    def spacer(self, after):
        """A small gap after a table (Word needs a paragraph between two tables)."""
        sp = self.doc.add_paragraph()
        fmt(sp, after=after, line=1.0)
        sp.paragraph_format.line_spacing = Pt(4)
        self.spacers.add(sp._p)

    def drop_trailing_spacer(self):
        """A spacer ending a page could spill onto a page of its own before a page break."""
        last = self.doc.paragraphs[-1]
        if last._p in self.spacers:
            last._p.getparent().remove(last._p)

    @staticmethod
    def _frame(p):
        """A thin grey border around a picture paragraph (screenshots on white pages)."""
        ppr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        for side in ("top", "left", "bottom", "right"):
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:val"), "nil")
            bdr.append(el)
        ppr.append(bdr)
        for blip in p._p.iter(qn("pic:spPr")):
            ln = OxmlElement("a:ln")
            ln.set("w", "6350")
            fill = OxmlElement("a:solidFill")
            clr = OxmlElement("a:srgbClr")
            clr.set("val", "94A3B8")
            fill.append(clr)
            ln.append(fill)
            blip.append(ln)

    def equation(self, b):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.tab_stops.add_tab_stop(Pt(TEXT_W / 2), WD_TAB_ALIGNMENT.CENTER)
        pf.tab_stops.add_tab_stop(Pt(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
        set_font(p.add_run("\t"), 12)
        omath = m("oMath", *EQUATIONS[b.name]())
        p._p.append(omath)
        set_font(p.add_run(f"\t({b.num})"), 12)
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 4, 8, 1.15)
        bookmark(p, "eq_" + b.num.replace(".", "_"))

    def code(self, b):
        if b.title:
            p = self.doc.add_paragraph()
            set_font(p.add_run(b.title), 10, italic=True)
            fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 4, 2, 1.0, keep=True)
        p = self.doc.add_paragraph()
        for i, line in enumerate(b.lines):
            r = set_font(p.add_run(line.replace("\t", "  ") or " "), 9, font=MONO)
            if i < len(b.lines) - 1:
                r.add_break()
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 10, 1.0, together=True)
        pf = p.paragraph_format
        pf.left_indent = Pt(8)
        pf.right_indent = Pt(4)
        ppr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F1F5F9")
        bdr = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        for k, val in (("w:val", "single"), ("w:sz", "18"), ("w:space", "6"), ("w:color", "0F766E")):
            left.set(qn(k), val)
        bdr.append(left)
        ppr.append(bdr)
        ppr.append(shd)

    def references(self, items):
        for key, text in sorted(items, key=lambda kv: self.cites[kv[0]]):
            p = self.doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Pt(30)
            pf.first_line_indent = Pt(-30)
            pf.tab_stops.add_tab_stop(Pt(30))
            set_font(p.add_run(f"[{self.cites[key]}]	"), 12)
            add_inline(p, text, 12)
            fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 6, 1.0)

    def reserved(self):
        p = self.doc.add_paragraph()
        set_font(p.add_run(RESERVED_NOTE), 10, italic=True, color="808080")
        fmt(p, WD_ALIGN_PARAGRAPH.LEFT, 6, 0, 1.0)
        # The heading's page plus RESERVED_PAGES - 1 empty pages; the next heading starts on
        # a new page by itself, so the last empty page needs no break of its own.
        for _ in range(RESERVED_PAGES - 1):
            self.page_break()
        last = self.doc.add_paragraph()
        fmt(last, after=0, line=1.0)
        bookmark(p, "reserved_testing")


# --------------------------------------------------------------------------- build


def build(pages):
    blocks = load_content()
    labels = number(blocks)
    ack = parse_file(CONTENT / "prelims" / "acknowledgement.md")
    R = Report(pages)
    R.labels = labels
    R.cites = cite_order(blocks)

    # Pass over content first so the lists know their entries, then lay the document out in order.
    R.title_page()
    sec = R.doc.add_section(WD_SECTION.NEW_PAGE)
    page_field_footer(sec, "lowerRoman", 1)
    R.declaration()
    R.certificate()
    R.acknowledgement(ack)
    chapters = [(b.num, b.title) for b in blocks if b.kind == "chapter"]
    R.contents(chapters)
    figs = []
    tabs = []
    for b in blocks:
        if b.kind == "figure":
            figs.append(("fig_" + b.num.replace(".", "_"), b.num, b.caption))
        elif b.kind == "phones":
            for (path, cap, _), num in zip(b.items, b.nums):
                figs.append(("fig_" + num.replace(".", "_"), num, cap))
        elif b.kind == "table":
            tabs.append(("tab_" + b.num.replace(".", "_"), b.num, b.caption))
    R.list_of("LIST OF FIGURES", "pre_lof", [(mk, n, R.refs(c)) for mk, n, c in figs], "Fig.")
    R.list_of("LIST OF TABLES", "pre_lot", [(mk, n, R.refs(c)) for mk, n, c in tabs], "Table")

    sec = R.doc.add_section(WD_SECTION.NEW_PAGE)
    page_field_footer(sec, "decimal", 1)
    current = 0
    last_p = None
    after_reserved = False
    for b in blocks:
        if b.kind == "chapter" or (b.kind == "h2" and (getattr(b, "newpage", False) or after_reserved)):
            R.drop_trailing_spacer()
            last_p = R.doc.paragraphs[-1]
        if b.kind == "chapter":
            if current:
                bookmark(last_p, f"ch{current}_end")
            current = b.num
            R.chapter(b)
        elif b.kind == "h2":
            if after_reserved:
                b.newpage = True
                after_reserved = False
            last_p = R.heading(b, 2)
            continue
        elif b.kind == "h3":
            R.heading(b, 3)
        elif b.kind == "p":
            last_p = R.para(b.text)
            continue
        elif b.kind == "bullets":
            R.bullets(b.items)
        elif b.kind == "numbers":
            R.numbers(b.items)
        elif b.kind == "table":
            R.table(b)
        elif b.kind == "figure":
            R.figure(b)
        elif b.kind == "phones":
            R.phones(b)
        elif b.kind == "eq":
            R.equation(b)
        elif b.kind == "code":
            R.code(b)
        elif b.kind == "pagebreak":
            R.page_break()
        elif b.kind == "refs":
            R.references(b.items)
        elif b.kind == "pagebreak_soft":
            after_reserved = True
        elif b.kind == "reserved":
            R.reserved()
            after_reserved = True
        last_p = R.doc.paragraphs[-1]
    bookmark(last_p, f"ch{current}_end")
    R.doc.save(DOCX)
    return R, blocks


def to_pdf():
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(DOCX2PDF), str(DOCX), str(PDF)],
                   check=True)


def roman(n):
    out = ""
    for val, sym in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= val:
            out += sym
            n -= val
    return out


def read_pages(R, blocks):
    """Printed page number of every bookmark target, found from the PDF's text."""
    doc = pymupdf.open(PDF)
    texts = [pg.get_text() for pg in doc]
    first_ch = next(i for i, t in enumerate(texts) if re.search(r"^Chapter 1\s*$", t, re.M))
    printed = {}
    for i in range(len(texts)):
        printed[i] = str(i - first_ch + 1) if i >= first_ch else roman(i)  # title page is index 0, unnumbered
    pages = {}

    def find(pattern, start=0, flags=re.M):
        for i in range(start, len(texts)):
            if re.search(pattern, texts[i], flags):
                return i
        raise SystemExit(f"not found in PDF: {pattern}")

    pages["pre_declaration"] = printed[find(r"^DECLARATION BY THE STUDENT")]
    pages["pre_certificate"] = printed[find(r"^CERTIFICATE BY THE SUPERVISOR")]
    pages["pre_ack"] = printed[find(r"^ACKNOWLEDGEMENT\s*$")]
    pages["pre_toc"] = printed[find(r"^Table of Contents\s*$")]
    lof = find(r"^LIST OF FIGURES\s*$")
    lot = find(r"^LIST OF TABLES\s*$")
    pages["pre_lof"], pages["pre_lot"] = printed[lof], printed[lot]
    ch_idx = {}
    for b in blocks:
        if b.kind == "chapter":
            ch_idx[b.num] = find(rf"^Chapter {b.num}\s*$", first_ch)
            pages[f"ch{b.num}_start"] = printed[ch_idx[b.num]]
    nums = sorted(ch_idx)
    for k, n in enumerate(nums):
        end = ch_idx[nums[k + 1]] - 1 if k + 1 < len(nums) else len(texts) - 1
        pages[f"ch{n}_end"] = printed[end]
    for mark, num, _ in R.figures:
        pages[mark] = printed[find(rf"^Fig\. {re.escape(num)}:", first_ch)]
    for mark, num, _ in R.tables:
        pages[mark] = printed[find(rf"^Table {re.escape(num)}:", first_ch)]
    return pages, texts, first_ch


def main():
    BUILD.mkdir(exist_ok=True)
    pages: dict = {}
    for attempt in range(4):
        R, blocks = build(pages)
        to_pdf()
        found, texts, first_ch = read_pages(R, blocks)
        if found == pages:
            break
        pages = found
    else:
        sys.exit("page numbers did not settle")
    summary = {
        "pdf_pages": len(texts),
        "roman_pages": first_ch - 1,
        "arabic_pages": len(texts) - first_ch,
        "pages": pages,
        "figures": [f"Fig. {n}: {c}" for _, n, c in R.figures],
        "tables": [f"Table {n}: {c}" for _, n, c in R.tables],
        "to_fill": sorted(set(R.fill)),
    }
    (BUILD / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("pdf_pages", "roman_pages", "arabic_pages", "to_fill")}, indent=2,
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
