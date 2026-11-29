"""Оформление документа: стили ГОСТ-подобного вида, таблицы, рисунки, листинги.

Все размеры в сантиметрах, шрифт Times New Roman 14, интервал 1,5.
"""
from __future__ import annotations

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"
MONO = "Courier New"

TEXT_WIDTH_CM = 16.5  # 21 - 3.0 - 1.5


class Ctx:
    """Состояние сборки: документ, счётчики, оглавление."""

    def __init__(self, doc: Document, toc_pages: dict[str, int] | None = None):
        self.doc = doc
        self.tables = 0
        self.figures = 0
        self.listings = 0
        self.toc: list[tuple[int, str]] = []
        self.toc_pages = toc_pages or {}

    # ---------- счётчики и оглавление ----------
    def heading(self, level: int, text: str, register: bool = True) -> None:
        if register:
            self.toc.append((level, text))
        style = "H1RU" if level == 1 else "H2RU"
        par = self.doc.add_paragraph(style=style)
        par.add_run(text.upper() if level == 1 else text)


def _set_run_font(run, name: str = FONT, size: float | None = None, bold: bool | None = None,
                  italic: bool | None = None) -> None:
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _shade(element, fill: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def _cell_borders(cell, sz: int = 4, color: str = "000000") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def new_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(14)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(1.25)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    h1 = doc.styles.add_style("H1RU", 1)
    h1.base_style = normal
    h1.font.name = FONT
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0, 0, 0)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.first_line_indent = Cm(0)
    h1.paragraph_format.space_before = Pt(0)
    h1.paragraph_format.space_after = Pt(12)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.page_break_before = True

    h2 = doc.styles.add_style("H2RU", 1)
    h2.base_style = normal
    h2.font.name = FONT
    h2.font.size = Pt(14)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.first_line_indent = Cm(1.25)
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True

    cap = doc.styles.add_style("CaptionRU", 1)
    cap.base_style = normal
    cap.font.name = FONT
    cap.font.size = Pt(12)
    cap.font.italic = False
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.line_spacing = 1.0
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(12)

    listing = doc.styles.add_style("ListingRU", 1)
    listing.base_style = normal
    listing.font.name = MONO
    listing.font.size = Pt(9)
    listing.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    listing.paragraph_format.first_line_indent = Cm(0)
    listing.paragraph_format.line_spacing = 1.0
    listing.paragraph_format.space_before = Pt(4)
    listing.paragraph_format.space_after = Pt(4)
    listing.paragraph_format.keep_together = True
    return doc


def para(ctx: Ctx, text: str, bold: bool = False, align=None, indent: float | None = 1.25,
         space_after: float = 0, size: float = 14) -> None:
    p = ctx.doc.add_paragraph()
    if align is not None:
        p.paragraph_format.alignment = align
    p.paragraph_format.first_line_indent = Cm(indent) if indent is not None else Cm(0)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    _set_run_font(run, size=size, bold=bold)
    return p


def lead(ctx: Ctx, lead_text: str, text: str) -> None:
    """Абзац с выделенным началом."""
    p = ctx.doc.add_paragraph()
    r1 = p.add_run(lead_text)
    _set_run_font(r1, bold=True)
    r2 = p.add_run(text)
    _set_run_font(r2)
    return p


def bullets(ctx: Ctx, items: list[str]) -> None:
    for item in items:
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run("\u2013 ").bold = False
        _set_run_font(p.runs[-1])
        _set_run_font(p.add_run(item))


def table(ctx: Ctx, caption: str, headers: list[str], rows: list[list[str]],
          widths: list[float] | None = None, font: float = 12,
          align_first_left: bool = True) -> None:
    ctx.tables += 1
    n = ctx.tables
    cap = ctx.doc.add_paragraph(style="CaptionRU")
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cap.paragraph_format.space_before = Pt(12)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.keep_with_next = True
    _set_run_font(cap.add_run(f"Таблица {n} — {caption}"), size=12)

    t = ctx.doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    if widths is None:
        widths = [TEXT_WIDTH_CM / len(headers)] * len(headers)

    hdr = t.rows[0]
    hdr.height = Cm(0.8)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        _set_run_font(p.add_run(h), size=font, bold=True)
        _shade(cell._tc.get_or_add_tcPr(), "EDEDED")
        _cell_borders(cell)

    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Cm(widths[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.alignment = (WD_ALIGN_PARAGRAPH.LEFT if (i == 0 and align_first_left)
                                            else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            _set_run_font(p.add_run(val), size=font)
            _cell_borders(cells[i])

    # повторять шапку на следующей странице
    trPr = t.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def figure(ctx: Ctx, path: str, caption: str, width_cm: float = 16.0) -> None:
    ctx.figures += 1
    n = ctx.figures
    p = ctx.doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    cap = ctx.doc.add_paragraph(style="CaptionRU")
    _set_run_font(cap.add_run(f"Рисунок {n} — {caption}"), size=12)
    cap.paragraph_format.space_after = Pt(12)


def listing(ctx: Ctx, caption: str, code: str, size: float = 9) -> None:
    ctx.listings += 1
    n = ctx.listings
    cap = ctx.doc.add_paragraph(style="CaptionRU")
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cap.paragraph_format.space_before = Pt(10)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    _set_run_font(cap.add_run(f"Листинг {n} — {caption}"), size=12)

    p = ctx.doc.add_paragraph(style="ListingRU")
    pPr = p._p.get_or_add_pPr()
    _shade(pPr, "F5F5F5")
    borders = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "4")
        el.set(qn("w:color"), "B0B0B0")
        borders.append(el)
    pPr.append(borders)

    lines = code.split("\n")
    for i, line in enumerate(lines):
        if i:
            p.add_run().add_break()
        run = p.add_run(line if line else " ")
        _set_run_font(run, name=MONO, size=size)
    p.paragraph_format.space_after = Pt(10)


def page_footer(doc: Document) -> None:
    """Номер страницы внизу по центру для текущей секции."""
    sec = doc.sections[-1]
    footer = sec.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    _set_run_font(run, size=12)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


def toc_entry(ctx: Ctx, level: int, text: str, page: int | None) -> None:
    p = ctx.doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(0 if level == 1 else 0.75)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.tab_stops.add_tab_stop(
        Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    label = text.upper() if level == 1 else text
    r = p.add_run(label)
    _set_run_font(r, bold=(level == 1))
    p.add_run("\t")
    r2 = p.add_run(str(page) if page is not None else "00")
    _set_run_font(r2)


def new_section(doc: Document) -> None:
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
