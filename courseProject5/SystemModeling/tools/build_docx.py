"""Сборка текста курсовой работы в шаблон ПГУПС.

Скрипт заполняет предметные разделы шаблона «Курсовая работа.docx»:
введение, разделы 1–3, заключение, список литературы и приложение,
вставляет таблицы, рисунки, листинги и пересобирает содержание.

Запуск:  python tools/build_docx.py
Результат: «Курсовая работа (готовая).docx» в корне проекта.
"""

import json
import math
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT,
                            WD_TAB_LEADER)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "Курсовая работа.docx")
OUTPUT = os.path.join(BASE, "Курсовая работа (готовая).docx")
SRC_DIR = os.path.join(BASE, "src", "ru", "pgups", "cdn")
FIG_DIR = os.path.join(BASE, "figures")
RES_DIR = os.path.join(BASE, "results")
TOC_JSON = os.path.join(BASE, "tools", "toc_pages.json")

TNR = "Times New Roman"
COURIER = "Courier New"
BODY_SIZE = 14.0
CODE_SIZE = 7.8

KV = {}


def load_kv():
    with open(os.path.join(RES_DIR, "keyvalues.txt"), encoding="utf-8") as f:
        for row in f:
            row = row.strip()
            if "=" in row:
                key, value = row.split("=", 1)
                KV[key] = value


def num(value, digits=2, sign=False):
    """Форматирование числа в русской типографской традиции."""
    if isinstance(value, str):
        value = float(value)
    if math.isinf(value):
        return "∞"
    text = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return text.replace(".", ",").replace("-", "−")


def v(key, digits=2, sign=False):
    return num(KV[key], digits, sign)


def read_lines(rel_path):
    with open(os.path.join(SRC_DIR, rel_path), encoding="utf-8") as f:
        return f.read().splitlines()


def block(rel_path, start_text, count):
    """Фрагмент исходного файла: count строк, начиная со строки с start_text."""
    lines = read_lines(rel_path)
    for i, line in enumerate(lines):
        if start_text in line:
            return lines[i:i + count]
    raise SystemExit(f"Не найден фрагмент {start_text!r} в {rel_path}")


def block_method(rel_path, start_text):
    """Метод целиком: от строки с start_text до закрывающей скобки."""
    lines = read_lines(rel_path)
    i = next(k for k, line in enumerate(lines) if start_text in line)
    depth = 0
    started = False
    result = []
    for line in lines[i:]:
        result.append(line)
        depth += line.count("{") - line.count("}")
        if "{" in line:
            started = True
        if started and depth <= 0:
            break
    return result


class Doc:
    def __init__(self, document):
        self.d = document
        self.headings = []
        self.n_listing = 0
        self.n_table = 0
        self.n_figure = 0

    # ---------- низкоуровневые помощники ----------

    @staticmethod
    def _style_run(run, size, bold=False, italic=False, name=TNR, color=None):
        run.font.name = name
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        rfonts.set(qn("w:ascii"), name)
        rfonts.set(qn("w:hAnsi"), name)
        rfonts.set(qn("w:cs"), name)
        if color is not None:
            run.font.color.rgb = color

    def _markup(self, par, text, size=BODY_SIZE, bold=False, italic=False,
                name=TNR, color=None):
        pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|~[^~]+~)")
        for part in pattern.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                run = par.add_run(part[2:-2])
                self._style_run(run, size, True, italic, name, color)
            elif part.startswith("~") and part.endswith("~") and len(part) > 2:
                run = par.add_run(part[1:-1])
                self._style_run(run, size, bold, italic, name, color)
                run.font.subscript = True
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                run = par.add_run(part[1:-1])
                self._style_run(run, size, bold, True, name, color)
            else:
                run = par.add_run(part)
                self._style_run(run, size, bold, italic, name, color)

    def _para(self, style="Основной"):
        return self.d.add_paragraph(style=style)

    def _tune(self, par, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first=1.25,
              before=0, after=0, line=1.5, keep=False, left=0.0):
        pf = par.paragraph_format
        pf.alignment = align
        pf.first_line_indent = Cm(first) if first is not None else None
        pf.left_indent = Cm(left)
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = line
        pf.keep_with_next = keep
        return par

    # ---------- структурные элементы ----------

    def h1(self, text):
        par = self.d.add_paragraph(style="Heading 1")
        self._tune(par, WD_ALIGN_PARAGRAPH.CENTER, first=0, before=0, after=12,
                   keep=True)
        par.paragraph_format.page_break_before = True
        run = par.add_run(text)
        self._style_run(run, 16, True, False, TNR, RGBColor(0, 0, 0))
        self.headings.append((1, text))

    def h2(self, text):
        par = self.d.add_paragraph(style="Heading 2")
        self._tune(par, WD_ALIGN_PARAGRAPH.CENTER, first=0, before=12, after=6,
                   keep=True)
        run = par.add_run(text)
        self._style_run(run, 14, True, False, TNR, RGBColor(0, 0, 0))
        self.headings.append((2, text))

    def p(self, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=BODY_SIZE,
          first=1.25, before=0, after=0, keep=False, italic=False):
        par = self._para()
        self._tune(par, align, first, before, after, keep=keep)
        self._markup(par, text, size, italic=italic)
        return par

    def bullet(self, text):
        par = self._para()
        self._tune(par, WD_ALIGN_PARAGRAPH.JUSTIFY, first=1.25)
        self._markup(par, "– " + text)
        return par

    def formula(self, parts, number=None):
        par = self._para()
        self._tune(par, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=6, after=6,
                   line=1.0)
        pf = par.paragraph_format
        pf.tab_stops.add_tab_stop(Cm(8.1), WD_TAB_ALIGNMENT.CENTER)
        pf.tab_stops.add_tab_stop(Cm(16.4), WD_TAB_ALIGNMENT.RIGHT)
        run = par.add_run("\t")
        self._style_run(run, BODY_SIZE)
        for text, kind in parts:
            run = par.add_run(text)
            self._style_run(run, BODY_SIZE, italic=(kind == "v"), name=TNR)
            if kind == "sub":
                run.font.subscript = True
                run.font.italic = False
            if kind == "sup":
                run.font.superscript = True
                run.font.italic = False
        if number is not None:
            run = par.add_run("\t(" + str(number) + ")")
            self._style_run(run, BODY_SIZE)
        return par

    def figure(self, file_name, width_cm, caption):
        par = self.d.add_paragraph()
        self._tune(par, WD_ALIGN_PARAGRAPH.CENTER, first=0, before=8, after=4,
                   line=1.0, keep=True)
        run = par.add_run()
        run.add_picture(os.path.join(FIG_DIR, file_name), width=Cm(width_cm))
        self.n_figure += 1
        cap = self.d.add_paragraph()
        self._tune(cap, WD_ALIGN_PARAGRAPH.CENTER, first=0, before=0, after=10,
                   line=1.0)
        self._markup(cap, f"Рисунок {self.n_figure} – {caption}", 12)

    def table_caption(self, caption):
        self.n_table += 1
        par = self.d.add_paragraph()
        self._tune(par, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=10, after=4,
                   line=1.0, keep=True)
        self._markup(par, f"Таблица {self.n_table} – {caption}", 12)

    def table(self, caption, headers, rows, widths, aligns=None, font=11.0):
        self.table_caption(caption)
        table = self.d.add_table(rows=1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tbl = table._tbl
        tblPr = tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "5A5A5A")
            borders.append(el)
        tblPr.append(borders)
        margins = OxmlElement("w:tblCellMar")
        for side, width in (("top", 40), ("bottom", 40), ("left", 90), ("right", 90)):
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:w"), str(width))
            el.set(qn("w:type"), "dxa")
            margins.append(el)
        tblPr.append(margins)
        # фиксированные ширины столбцов: задаём сетку таблицы
        grid = tbl.find(qn("w:tblGrid"))
        if grid is not None:
            for grid_col, width in zip(grid.findall(qn("w:gridCol")), widths):
                grid_col.set(qn("w:w"), str(int(round(width * 567))))
        total = int(round(sum(widths) * 567))
        tblW = tblPr.find(qn("w:tblW"))
        if tblW is None:
            tblW = OxmlElement("w:tblW")
            tblPr.insert(0, tblW)
        tblW.set(qn("w:w"), str(total))
        tblW.set(qn("w:type"), "dxa")
        self._order_tblpr(tblPr)

        aligns = aligns or [WD_ALIGN_PARAGRAPH.CENTER] * len(headers)
        header = table.rows[0]
        hdr = OxmlElement("w:tblHeader")
        header._tr.get_or_add_trPr().append(hdr)
        for i, text in enumerate(headers):
            cell = header.cells[i]
            cell.width = Cm(widths[i])
            cell._tc.get_or_add_tcPr().append(self._shade("E8EDF3"))
            par = cell.paragraphs[0]
            self._tune(par, WD_ALIGN_PARAGRAPH.CENTER, first=0, line=1.0)
            self._markup(par, text, font, bold=True)

        for row in rows:
            cells = table.add_row().cells
            for i, text in enumerate(row):
                cell = cells[i]
                cell.width = Cm(widths[i])
                par = cell.paragraphs[0]
                self._tune(par, aligns[i], first=0, line=1.0)
                self._markup(par, text, font)
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
        for row in list(table.rows)[:-1]:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True
        return table

    _TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual",
                    "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
                    "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout",
                    "tblCellMar", "tblLook", "tblCaption", "tblDescription"]

    @classmethod
    def _order_tblpr(cls, tblPr):
        children = list(tblPr)
        children.sort(key=lambda el: cls._TBLPR_ORDER.index(
            el.tag.split("}")[-1]) if el.tag.split("}")[-1] in cls._TBLPR_ORDER
            else 99)
        for el in children:
            tblPr.remove(el)
        for el in children:
            tblPr.append(el)

    @staticmethod
    def _shade(fill):
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        return shd

    def listing(self, caption, lines):
        self.n_listing += 1
        cap = self.d.add_paragraph()
        self._tune(cap, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=10, after=3,
                   line=1.0, keep=True)
        self._markup(cap, f"Листинг {self.n_listing} – {caption}", 12)
        for i, line in enumerate(lines):
            par = self.d.add_paragraph()
            self._tune(par, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=0, after=0,
                       line=1.0, keep=(i < len(lines) - 1))
            par.paragraph_format.line_spacing = Pt(9.4)
            par.paragraph_format.left_indent = Cm(0.25)
            par._p.get_or_add_pPr().append(self._shade("F7F8FA"))
            run = par.add_run(line.replace("\t", "    ") if line.strip() else "")
            self._style_run(run, CODE_SIZE, False, False, COURIER)
        tail = self.d.add_paragraph()
        self._tune(tail, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=0, after=6,
                   line=1.0)

    def code_line(self, line, size=CODE_SIZE, after=0):
        par = self.d.add_paragraph()
        self._tune(par, WD_ALIGN_PARAGRAPH.LEFT, first=0, before=0, after=after,
                   line=1.0)
        par.paragraph_format.line_spacing = Pt(9.6)
        run = par.add_run(line)
        self._style_run(run, size, False, False, COURIER)
        return par


def build(toc_pages=None):
    document = Document(TEMPLATE)
    body = document.element.body

    children = list(body.iterchildren())
    start = None
    for i, el in enumerate(children):
        if el.tag == qn("w:p"):
            text = "".join(node.text or "" for node in el.iter(qn("w:t")))
            if text.strip() == "ВВЕДЕНИЕ":
                start = i
                break
    if start is None:
        raise SystemExit("Не найден заголовок ВВЕДЕНИЕ")
    for el in children[start:]:
        if el.tag == qn("w:sectPr"):
            continue
        body.remove(el)

    for el in list(body.iterchildren()):
        if el.tag == qn("w:sdt"):
            body.remove(el)

    doc = Doc(document)
    import course_content
    course_content.content(doc, sys.modules[__name__])

    # ---------- содержание ----------
    toc_pars = []
    title = document.add_paragraph()
    doc._tune(title, WD_ALIGN_PARAGRAPH.CENTER, first=0, before=0, after=14,
              line=1.0)
    run = title.add_run("СОДЕРЖАНИЕ")
    doc._style_run(run, 16, True, False, TNR, RGBColor(0, 0, 0))
    toc_pars.append(title)

    for level, text in doc.headings:
        par = document.add_paragraph()
        doc._tune(par, WD_ALIGN_PARAGRAPH.LEFT, first=0,
                  before=2 if level == 1 else 0, after=2, line=1.0,
                  left=0.0 if level == 1 else 0.9)
        par.paragraph_format.tab_stops.add_tab_stop(
            Cm(16.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        page = (toc_pages or {}).get(text, "00")
        doc._markup(par, text, 13 if level == 1 else 12)
        doc._markup(par, "\t" + str(page), 13 if level == 1 else 12)
        toc_pars.append(par)

    intro = None
    for par in document.paragraphs:
        if par.text.strip() == "ВВЕДЕНИЕ" and par.style.name == "Heading 1":
            intro = par
            break
    if intro is None:
        raise SystemExit("Не найден заголовок ВВЕДЕНИЕ после сборки")
    for par in toc_pars:
        intro._p.addprevious(par._p)

    # ---------- нумерация страниц ----------
    section = document.sections[0]
    section.different_first_page_header_footer = True
    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    inner = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), TNR)
    rfonts.set(qn("w:hAnsi"), TNR)
    rpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "24")
    rpr.append(sz)
    inner.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    inner.append(t)
    fld.append(inner)
    fp._p.append(fld)

    document.save(OUTPUT)
    print("Сохранено:", OUTPUT)
    print("Заголовков:", len(doc.headings), "| листингов:", doc.n_listing,
          "| таблиц:", doc.n_table, "| рисунков:", doc.n_figure)
    with open(os.path.join(BASE, "tools", "headings.json"), "w",
              encoding="utf-8") as f:
        json.dump([[lvl, text] for lvl, text in doc.headings], f,
                  ensure_ascii=False, indent=1)
    return doc.headings


def main():
    try:
        load_kv()
    except FileNotFoundError:
        pass
    toc_pages = None
    if os.path.exists(TOC_JSON):
        with open(TOC_JSON, encoding="utf-8") as f:
            toc_pages = json.load(f)
    build(toc_pages)


if __name__ == "__main__":
    main()
