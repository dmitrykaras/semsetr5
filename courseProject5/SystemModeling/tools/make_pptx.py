"""Сборка презентации к курсовой работе (GPSS-версия)."""

import json
import os
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(BASE, "figures")
OUT = os.path.join(BASE, "Презентация — Моделирование CDN.pptx")

DARK = RGBColor(0x1F, 0x38, 0x64)
ACCENT = RGBColor(0x2E, 0x74, 0xB5)
INK = RGBColor(0x21, 0x25, 0x2B)
GRAY = RGBColor(0x5A, 0x61, 0x6A)
LIGHT = RGBColor(0xEA, 0xF0, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
MONO = "Courier New"

TOKEN = re.compile(r"(~[^~]+~|\^[^\^]+\^)")


def load_json(name):
    with open(os.path.join(BASE, "results", name), encoding="utf-8") as f:
        return json.load(f)


def fmt(v, d=2, sign=False):
    s = f"{v:.{d}f}".replace(".", ",")
    if sign and v >= 0:
        s = "+" + s
    return s


def add_runs(par, text, size, color, bold=False, font=FONT):
    for chunk in TOKEN.split(text):
        if not chunk:
            continue
        run = par.add_run()
        if chunk.startswith("~") and chunk.endswith("~"):
            run.text = chunk[1:-1]
            run._r.get_or_add_rPr().set("baseline", "-25000")
        elif chunk.startswith("^") and chunk.endswith("^"):
            run.text = chunk[1:-1]
            run._r.get_or_add_rPr().set("baseline", "30000")
        else:
            run.text = chunk
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.name = font
        run.font.color.rgb = color


def textbox(slide, x, y, w, h, lines, size=18, color=INK, bold=False,
            align=PP_ALIGN.LEFT, font=FONT, spacing=1.05, after=6, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    if isinstance(lines, str):
        lines = [lines]
    for i, line in enumerate(lines):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.line_spacing = spacing
        par.space_after = Pt(after)
        add_runs(par, line, size, color, bold, font)
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=False, shadow=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    if radius:
        shape.adjustments[0] = 0.08
    shape.shadow.inherit = False
    return shape


def slide_header(prs, title, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    textbox(slide, 0.6, 0.28, 12.1, 0.75, title, size=27, color=DARK, bold=True,
            anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 0.6, 1.08, 12.13, 0.035, ACCENT)
    textbox(slide, 0.6, 7.08, 9.0, 0.3, "Моделирование CDN с динамическим кэшированием",
            size=10, color=GRAY)
    textbox(slide, 11.7, 7.08, 1.03, 0.3, str(page), size=10, color=GRAY,
            align=PP_ALIGN.RIGHT)
    return slide


def table(slide, x, y, w, rows, col_widths, font_size=14, header=True,
          row_h=0.42):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(w), Inches(row_h * len(rows)))
    tbl = shape.table
    total = sum(col_widths)
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            par = tf.paragraphs[0]
            par.alignment = PP_ALIGN.CENTER if c > 0 else PP_ALIGN.LEFT
            add_runs(par, val, font_size, WHITE if (header and r == 0) else INK,
                     bold=(header and r == 0))
            cell.fill.solid()
            if header and r == 0:
                cell.fill.fore_color.rgb = DARK
            else:
                cell.fill.fore_color.rgb = WHITE if r % 2 else LIGHT
    return shape


def picture(slide, name, x, y, w, h, caption=None, cap_size=13):
    path = os.path.join(FIG, name)
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                             Inches(pw), Inches(ph))
    if caption:
        textbox(slide, x, y + h + 0.05, w, 0.4, caption, size=cap_size, color=GRAY,
                align=PP_ALIGN.CENTER)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def main():
    base = load_json("gpss_base.json")
    sens = load_json("gpss_sens.json")
    e = base["edge"]
    qo = base["origin_queue"]
    hist = base["rt_hist"]
    wqo_hist = base["wqo_hist"]
    T0 = base["mean_ms"]
    uO = base["origin_util"]
    Te = sum(x["q_ave_time"] + x["ave_time"] for x in e) / 3
    To = qo["ave_time"] + base["origin_ave_time"]
    rhoe = sum(x["util"] for x in e) / 3
    Lo = qo["ave_cont"] + base["origin_util"]
    devT = 100 * (T0 - 12.5) / 12.5
    devU = 100 * (uO - 2 / 3) / (2 / 3)
    s08 = sens["0.8"]
    s09 = sens["0.9"]
    s07 = sens["0.7"]
    dev08 = 100 * (s08["mean"] - 12.5) / 12.5
    dev09 = 100 * (s09["mean"] - 9.75) / 9.75
    first2 = 100.0 * (hist[0] + hist[1]) / sum(hist)
    by40 = 100.0 * sum(hist[:8]) / sum(hist)
    p0 = 100.0 * qo["entry0"] / qo["entries"]
    p2 = 100.0 * (wqo_hist[0] + wqo_hist[1]) / sum(wqo_hist)
    runs07 = s07.get("runs") or []
    spread07 = (fmt(min(runs07), 0) + "–" + fmt(max(runs07), 0)) if runs07 else ""

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # ---------- 1. титульный ----------
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 13.333, 2.95, DARK)
    textbox(s, 0.7, 0.35, 12, 0.45, "КУРСОВАЯ РАБОТА", size=18, color=RGBColor(0xBF, 0xD3, 0xEE),
            bold=True)
    textbox(s, 0.7, 0.82, 12, 0.45, "по дисциплине «Моделирование систем»", size=18,
            color=WHITE)
    textbox(s, 0.7, 1.38, 12.0, 1.35, "Моделирование CDN с динамическим кэшированием",
            size=30, color=WHITE, bold=True)
    textbox(s, 0.7, 3.15, 12.0, 0.9,
            ["Имитационная модель в среде GPSS World", "Аналитическая модель — разомкнутая сеть Джексона"],
            size=20, color=DARK, spacing=1.2)
    rect(s, 0.7, 4.3, 4.2, 0.03, ACCENT)
    textbox(s, 0.7, 4.55, 12.0, 1.3,
            ["Выполнил: Д.А. Карась, группа ИВБ-411", "Руководитель: В.А. Гончаренко"],
            size=17, color=INK, spacing=1.3)
    textbox(s, 0.7, 6.4, 12.0, 0.5, "Санкт-Петербург · 2026", size=15, color=GRAY)
    notes(s, "Здравствуйте. Тема моей курсовой работы — моделирование CDN с динамическим "
             "кэшированием. Работа состоит из аналитической модели на основе сети Джексона и "
             "имитационной модели в GPSS World. Сейчас коротко покажу постановку задачи, "
             "модель, результаты и выводы.")

    # ---------- 2. цель и задачи ----------
    s = slide_header(prs, "Цель и задачи работы", 2)
    rect(s, 0.6, 1.45, 12.13, 1.05, LIGHT, radius=True)
    textbox(s, 0.85, 1.58, 11.7, 0.85,
            ["Цель — определить среднее время ответа системы и загрузку Origin-сервера, оценить "
             "влияние вероятности попадания в кэш на среднее время отклика."],
            size=18, color=DARK, bold=False, spacing=1.1)
    textbox(s, 0.6, 2.75, 6.0, 0.4, "Задачи", size=20, color=DARK, bold=True)
    textbox(s, 0.6, 3.2, 12.1, 3.3, [
        "– построить аналитическую модель CDN в виде разомкнутой сети Джексона (4 узла);",
        "– разработать имитационную модель в GPSS World и смоделировать 100 000 запросов;",
        "– определить среднее время ответа системы и загрузку Origin;",
        "– оценить влияние P~hit~ на среднее время отклика (0,7; 0,8; 0,9);",
        "– сопоставить результаты имитации с аналитической моделью.",
    ], size=18, color=INK, spacing=1.2)
    notes(s, "Цель работы — определить среднее время ответа и загрузку Origin, а также оценить "
             "влияние вероятности попадания в кэш. Пять задач соответствуют пунктам задания: "
             "аналитическая модель, имитационная модель, среднее время, загрузка, влияние P_hit "
             "и сравнение с аналитикой.")

    # ---------- 3. исходные данные ----------
    s = slide_header(prs, "Исходные данные и схема системы", 3)
    picture(s, "fig1_scheme.png", 0.45, 1.45, 7.6, 4.4)
    textbox(s, 8.25, 1.5, 4.5, 0.4, "Параметры", size=20, color=DARK, bold=True)
    textbox(s, 8.25, 2.0, 4.5, 4.4, [
        "λ = 2000 запросов/с — входной поток",
        "μ~e~ = 800 запросов/с — каждый edge-сервер (3 шт.)",
        "μ~o~ = 600 запросов/с — Origin-сервер",
        "P~hit~ = 0,8 — вероятность попадания в кэш",
        "t~net~ = 10 мс — передача edge ↔ Origin",
        "N = 100 000 запросов",
    ], size=16, color=INK, spacing=1.15, after=10)
    textbox(s, 0.6, 6.05, 12.0, 0.8,
            ["Попадание (80 %) обслуживается только на edge; промах (20 %) идёт на Origin и "
             "дважды проходит сеть (2·t~net~ = 20 мс)."],
            size=15, color=GRAY)
    notes(s, "Исходные данные из задания: три edge-сервера по 800 запросов в секунду, Origin на "
             "600, входной поток 2000, вероятность попадания 0,8. Каждый запрос часто "
             "обрабатывается на одном из edge, а при промахе дополнительно на Origin; это "
             "дважды добавляет по 10 мс сетевой задержки.")

    # ---------- 4. аналитическая модель ----------
    s = slide_header(prs, "Аналитическая модель: узлы M/M/1 и время отклика", 4)
    rect(s, 0.6, 1.4, 7.3, 3.9, LIGHT, radius=True)
    textbox(s, 0.85, 1.55, 6.9, 3.6, [
        "ρ~e~ = λ~e~/μ~e~ = λ/(3·μ~e~) = 0,833",
        "λ~o~ = λ·(1 − P~hit~) = 400 запросов/с",
        "ρ~o~ = λ~o~/μ~o~ = 0,667",
        "T~e~ = 1/(μ~e~ − λ~e~) = 7,5 мс",
        "T~o~ = 1/(μ~o~ − λ~o~) = 5,0 мс",
        "T = T~e~ + (1 − P~hit~)·(T~o~ + 2·t~net~)",
    ], size=17, color=INK, spacing=1.25, after=7)
    rect(s, 8.2, 1.4, 4.53, 1.85, DARK, radius=True)
    textbox(s, 8.45, 1.55, 4.1, 0.5, "Среднее время отклика", size=14, color=RGBColor(0xBF, 0xD3, 0xEE))
    textbox(s, 8.45, 1.95, 4.1, 0.7, "12,5 мс", size=36, color=WHITE, bold=True)
    rect(s, 8.2, 3.4, 4.53, 1.9, LIGHT, radius=True)
    textbox(s, 8.45, 3.52, 4.1, 0.4, "Загрузка Origin", size=14, color=GRAY)
    textbox(s, 8.45, 3.9, 4.1, 0.7, "0,667", size=36, color=DARK, bold=True)
    textbox(s, 0.6, 5.55, 12.1, 0.8,
            ["Теорема Джексона: стационарное распределение в узлах факторизуется, средние "
             "времена складываются с учётом коэффициентов посещаемости (v~e~ = 1, v~o~ = 1 − P~hit~)."],
            size=15, color=GRAY)
    notes(s, "Каждый узел — M/M/1. Загрузка edge 0,833, Origin 0,667. По теореме Джексона "
             "среднее время равно сумме времён пребывания в узлах: крайний сервер даёт 7,5 мс, "
             "пятая часть запросов заходит на Origin (5 мс) и дважды проходит сеть (20 мс). "
             "Итого 12,5 мс.")

    # ---------- 5. граница устойчивости ----------
    s = slide_header(prs, "Сеть Джексона и граница устойчивости", 5)
    textbox(s, 0.6, 1.45, 12.1, 2.4, [
        "– разомкнутая сеть из 4 узлов: три edge-сервера и Origin;",
        "– поток промахов — прореживание пуассоновского потока (теорема Берка), также пуассоновский;",
        "– условие стационарности: загрузка каждого узла меньше единицы;",
        "– для заданных параметров ограничение возникает только на Origin.",
    ], size=18, color=INK, spacing=1.2, after=8)
    rect(s, 0.6, 3.85, 12.13, 1.15, LIGHT, radius=True)
    textbox(s, 0.95, 4.0, 11.5, 0.85,
            "ρ~o~ < 1   ⇔   P~hit~ > 1 − μ~o~/λ = 1 − 600/2000 = 0,7",
            size=26, color=DARK, bold=True, align=PP_ALIGN.CENTER)
    textbox(s, 0.6, 5.25, 12.1, 0.5,
            "При P~hit~ = 0,7 поток промахов равен 600 запросам/с — ровно производительности Origin.",
            size=18, color=INK)
    textbox(s, 0.6, 5.85, 12.1, 0.6,
            "Очередь на Origin неограниченно растёт: стационарного режима не существует.",
            size=18, color=RGBColor(0xB0, 0x3A, 0x2A), bold=True)
    notes(s, "Ключевой момент. Условие устойчивости: загрузка Origin меньше единицы. Отсюда "
             "P_hit больше 1 минус μ_o/λ, то есть больше 0,7. При 0,7 поток промахов 600 в "
             "секунду равен производительности Origin — стационарного режима нет, очередь растёт.")

    # ---------- 6. модель GPSS ----------
    s = slide_header(prs, "Имитационная модель в GPSS World", 6)
    table(s, 0.6, 1.4, 6.3, [
        ["Объект", "Имя", "Назначение"],
        ["FACILITY", "EDGE1–3, ORIGIN", "серверы"],
        ["QUEUE", "QE1–3, QO", "очереди"],
        ["TABLE", "RT", "гистограмма отклика"],
        ["QTABLE", "WQO", "гистограмма ожидания"],
    ], [1.35, 1.9, 2.4], font_size=14, row_h=0.45)
    textbox(s, 7.25, 1.4, 5.5, 0.4, "Блоки модели", size=19, color=DARK, bold=True)
    textbox(s, 7.25, 1.85, 5.5, 4.5, [
        "GENERATE — входной поток, 0,5 мс",
        "TRANSFER — выбор edge (1/3) и промах (0,2)",
        "QUEUE / SEIZE / DEPART — очередь и занятие",
        "ADVANCE — экспоненциальное обслуживание",
        "RELEASE — освобождение",
        "TABULATE RT — запись в гистограмму",
        "TERMINATE 1 — завершение запроса",
        "ADVANCE 10 — передача edge ↔ Origin",
    ], size=15, color=INK, spacing=1.15, after=7)
    textbox(s, 0.6, 5.75, 12.1, 0.9,
            ["Время моделирования — миллисекунды; случайные величины — функция Exponential; "
             "прогон завершается командой START 100000."],
            size=15, color=GRAY)
    notes(s, "Модель в GPSS описывает каждый запрос транзактом, который движется по блокам. "
             "Устройства — серверы, очереди — накопители, таблицы — гистограммы. GPSS сам ведёт "
             "календарь событий, поэтому в модели нет явного цикла по времени.")

    # ---------- 7. листинг ----------
    s = slide_header(prs, "Модель CDN на GPSS (фрагмент)", 7)
    rect(s, 0.6, 1.35, 12.13, 5.65, RGBColor(0xF4, 0xF6, 0xFA), radius=True)
    code = [
        "        GENERATE (Exponential(2,0,0.5)),,,100000",
        "        TRANSFER .6667,E1,E23",
        "E23     TRANSFER .5,E2,E3",
        "E1      QUEUE   QE1",
        "        SEIZE   EDGE1",
        "        DEPART  QE1",
        "        ADVANCE (Exponential(3,0,1.25))",
        "        RELEASE EDGE1",
        "        TRANSFER .2,,LMISS       ; 20 % — промах",
        "        TABULATE RT",
        "        TERMINATE 1",
        "LMISS   ADVANCE 10               ; edge -> Origin",
        "        QUEUE   QO",
        "        SEIZE   ORIGIN",
        "        DEPART  QO",
        "        ADVANCE (Exponential(6,0,1.6667))",
        "        RELEASE ORIGIN",
        "        ADVANCE 10               ; Origin -> edge",
        "        TABULATE RT",
        "        TERMINATE 1",
        "        START   100000",
    ]
    textbox(s, 0.85, 1.5, 11.7, 5.4, code, size=13, color=INK, font=MONO, spacing=1.0, after=2)
    notes(s, "Основной фрагмент модели. GENERATE создаёт 100 тысяч транзактов. TRANSFER делит "
             "поток на три edge по одной трети. Каждый edge — стандартная последовательность "
             "QUEUE, SEIZE, ADVANCE, RELEASE. Затем с вероятностью 0,2 запрос уходит на метку "
             "LMISS: две задержки по 10 мс и обслуживание на Origin. В конце TABULATE RT "
             "записывает время отклика в таблицу.")

    # ---------- 8. статистика GPSS ----------
    s = slide_header(prs, "Статистика, гистограммы и отчёт в GPSS World", 8)
    textbox(s, 0.6, 1.4, 6.3, 0.4, "Встроенные средства", size=19, color=DARK, bold=True)
    textbox(s, 0.6, 1.9, 6.2, 4.6, [
        "TABLE RT: M1, классы по 5 мс — гистограмма времени отклика",
        "QTABLE WQO: QO, классы по 2 мс — гистограмма ожидания",
        "Table Window — просмотр гистограмм",
        "Plot Window — временные диаграммы (Q$QO)",
        "Стандартный отчёт: FACILITIES, QUEUES, TABLES",
        "RMULT — разные начальные значения датчиков для серии прогонов",
    ], size=15, color=INK, spacing=1.15, after=9)
    rect(s, 7.2, 1.4, 5.53, 4.9, RGBColor(0xF4, 0xF6, 0xFA), radius=True)
    textbox(s, 7.4, 1.5, 5.2, 0.4, "отчёт → FACILITIES", size=13, color=GRAY, font=MONO)
    textbox(s, 7.4, 1.85, 5.2, 3.9, [
        "FACILITY  ENTRIES  UTIL.  AVE.TIME",
        "EDGE1    %7d   %.3f   %.3f" % (e[0]["entries"], e[0]["util"], e[0]["ave_time"]),
        "EDGE2    %7d   %.3f   %.3f" % (e[1]["entries"], e[1]["util"], e[1]["ave_time"]),
        "EDGE3    %7d   %.3f   %.3f" % (e[2]["entries"], e[2]["util"], e[2]["ave_time"]),
        "ORIGIN   %7d   %.3f   %.3f" % (base["origin_entries"], uO, base["origin_ave_time"]),
        "",
        "QUEUE   AVE.CONT.  AVE.TIME",
        "QO         %.3f     %.3f" % (qo["ave_cont"], qo["ave_time"]),
    ], size=12, color=INK, font=MONO, spacing=1.15, after=1)
    notes(s, "GPSS собирает статистику сам. Гистограммы задаются командами TABLE и QTABLE, "
             "блок TABULATE записывает значение. Смотреть можно в окне Table Window, временные "
             "диаграммы — в Plot Window, сводка — в стандартном отчёте по разделам FACILITIES, "
             "QUEUES и TABLES. Это и есть встроенные средства визуализации GPSS World.")

    # ---------- 9. результаты ----------
    s = slide_header(prs, "Результаты базового прогона (100 000 запросов)", 9)
    table(s, 0.6, 1.45, 7.3, [
        ["Показатель", "GPSS World", "Джексон"],
        ["Среднее время отклика T, мс", fmt(T0, 3), "12,500"],
        ["Время на edge T~e~, мс", fmt(Te, 2), "7,50"],
        ["Время на Origin T~o~, мс", fmt(To, 2), "5,00"],
        ["Загрузка edge ρ~e~", fmt(rhoe, 4), "0,8333"],
        ["Загрузка Origin ρ~o~", fmt(uO, 4), "0,6667"],
        ["Число заявок на Origin L~o~", fmt(Lo, 3), "2,000"],
    ], [3.3, 2.1, 1.9], font_size=14, row_h=0.44)
    rect(s, 8.25, 1.45, 4.48, 1.6, DARK, radius=True)
    textbox(s, 8.45, 1.55, 4.1, 0.4, "Среднее время ответа", size=13, color=RGBColor(0xBF, 0xD3, 0xEE))
    textbox(s, 8.45, 1.9, 4.1, 0.7, fmt(T0, 3) + " мс", size=32, color=WHITE, bold=True)
    rect(s, 8.25, 3.2, 4.48, 1.6, LIGHT, radius=True)
    textbox(s, 8.45, 3.3, 4.1, 0.4, "Загрузка Origin", size=13, color=GRAY)
    textbox(s, 8.45, 3.65, 4.1, 0.7, fmt(uO, 3), size=32, color=DARK, bold=True)
    textbox(s, 0.6, 4.95, 12.1, 1.4, [
        "Расхождение с аналитикой: T — " + fmt(devT, 1, sign=True) +
        " %, загрузка Origin — " + fmt(devU, 1, sign=True) + " %.",
        "Десять независимых прогонов: " + fmt(s08["mean"], 3) + " ± " + fmt(s08["ci"], 3) +
        " мс (отклонение " + fmt(dev08, 2, sign=True) + " %).",
    ], size=17, color=INK, spacing=1.2, after=8)
    notes(s, "Базовый прогон дал " + fmt(T0, 3) + " мс — против 12,5 по Джексону, и загрузку "
             "Origin " + fmt(uO, 3) + ". Статистика устройств и очередей совпадает с теорией: "
             "edge " + fmt(rhoe, 3) + ", очередь QO " + fmt(qo["ave_cont"], 2) + " заявки. "
             "Десять независимых прогонов дали " + fmt(s08["mean"], 3) + " ± " +
             fmt(s08["ci"], 3) + " мс — в пределах погрешности.")

    # ---------- 10. гистограммы ----------
    s = slide_header(prs, "Гистограммы времени отклика и ожидания", 10)
    picture(s, "fig2_table_rt.png", 0.45, 1.35, 6.15, 3.6,
            "Рис. 2 — TABLE RT: окно Table Window")
    picture(s, "fig3_table_wqo.png", 6.75, 1.35, 6.15, 3.6,
            "Рис. 3 — QTABLE WQO: окно Table Window")
    textbox(s, 0.6, 5.35, 12.1, 1.4, [
        "Время отклика: " + fmt(first2, 1) + " % запросов — в первых двух классах, " +
        fmt(by40, 0) + " % — до 40 мс; правый хвост — промахи, прошедшие Origin.",
        "Ожидание к Origin: " + fmt(p0, 0) + " % запросов не ждут вовсе, среднее — " +
        fmt(base["mean_wait_origin"], 2) + " мс.",
    ], size=15, color=INK, spacing=1.2)
    notes(s, "Гистограммы получены в окне Table Window. Время отклика имеет вид смеси: основная "
             "масса — попадания около 2-5 мс, правый хвост — промахи с передачей на Origin. "
             "Ожидание в очереди к Origin: треть запросов не ждёт, среднее 3,2 мс.")

    # ---------- 11. влияние P_hit ----------
    s = slide_header(prs, "Влияние вероятности попадания в кэш", 11)
    table(s, 0.6, 1.45, 5.5, [
        ["P~hit~", "ρ~o~", "T~GPSS~, мс", "T~ан~, мс"],
        ["0,70", "1,000", fmt(s07["mean"], 1), "∞"],
        ["0,80", "0,667", fmt(s08["mean"], 2), "12,50"],
        ["0,90", "0,333", fmt(s09["mean"], 2), "9,75"],
    ], [1.1, 1.3, 1.6, 1.4], font_size=15, row_h=0.5)
    textbox(s, 0.6, 3.85, 5.5, 2.4, [
        "– при 0,9 время " + fmt(s09["mean"], 2) + " мс, расхождение " +
        fmt(dev09, 1, sign=True) + " %;",
        "– при 0,8 — " + fmt(s08["mean"], 2) + " мс, расхождение " +
        fmt(dev08, 2, sign=True) + " %;",
        "– при 0,7 — " + fmt(s07["mean"], 1) + " мс при разбросе " + spread07 + " мс между прогонами;",
        "– причина — ρ~o~ = 1 и отсутствие стационарного режима.",
    ], size=15, color=INK, spacing=1.15, after=7)
    picture(s, "fig4_t_vs_phit.png", 6.3, 1.3, 6.6, 4.6)
    notes(s, "При 0,9 и 0,8 модель совпадает с аналитикой в пределах 1 %. При 0,7 модель "
             "показывает " + fmt(s07["mean"], 1) + " мс, но разброс между прогонами огромный — от " +
             fmt(min(runs07), 0) + " до " + fmt(max(runs07), 0) + " мс. Это не ошибка, а "
             "следствие того, что загрузка Origin равна единице и стационарного среднего не "
             "существует.")

    # ---------- 12. очереди и устойчивость ----------
    s = slide_header(prs, "Очереди и устойчивость по данным отчёта", 12)
    table(s, 0.6, 1.5, 7.6, [
        ["P~hit~", "T, мс", "ρ~o~", "MAX QO", "Диапазон T, мс"],
        ["0,70", fmt(s07["mean"], 1), "0,995", str(s07["maxq"]),
         fmt(min(runs07), 1) + "–" + fmt(max(runs07), 1)],
        ["0,80", fmt(s08["mean"], 2), "0,669", str(s08["maxq"]),
         fmt(min(s08["runs"]), 1) + "–" + fmt(max(s08["runs"]), 1)],
        ["0,90", fmt(s09["mean"], 2), "0,335", str(s09["maxq"]),
         fmt(min(s09["runs"]), 1) + "–" + fmt(max(s09["runs"]), 1)],
    ], [1.2, 1.4, 1.2, 1.5, 2.3], font_size=15, row_h=0.5)
    textbox(s, 8.5, 1.5, 4.3, 3.8, [
        "– при 0,8 средняя длина очереди QO " + fmt(qo["ave_cont"], 2) +
        " заявки, максимальная — " + str(qo["max"]) + ";",
        "– при 0,7 максимальная очередь достигает " + str(s07["maxq"]) +
        " заявок: стационарного режима нет;",
        "– разброс средних при 0,7 (" + spread07 + " мс) объясняется случайным "
        "блужданием очереди при загрузке, равной единице.",
    ], size=14, color=INK, spacing=1.15, after=8)
    textbox(s, 0.6, 4.0, 12.1, 0.9,
            ["По 10 независимых прогонов для каждого значения P_hit; статистика — из "
             "стандартного отчёта GPSS World (QUEUES, FACILITIES)."],
            size=14, color=GRAY)
    notes(s, "При P_hit 0,8 средняя длина очереди к Origin 1,29 заявки, максимум 21. "
             "При 0,7 очередь в отдельных прогонах достигает " + str(s07["maxq"]) +
             " заявок — стационарного режима нет, разброс средних от " +
             fmt(min(runs07), 0) + " до " + fmt(max(runs07), 0) + " мс.")

    # ---------- 13. выводы ----------
    s = slide_header(prs, "Выводы", 13)
    textbox(s, 0.6, 1.5, 12.1, 4.2, [
        "– аналитическая модель даёт T = 12,5 мс и ρ~o~ = 0,667;",
        "– имитация в GPSS: " + fmt(T0, 3) + " мс и " + fmt(uO, 3) + " (по 10 прогонам — " +
        fmt(s08["mean"], 3) + " ± " + fmt(s08["ci"], 3) + " мс);",
        "– гистограммы TABLE/QTABLE показывают распределение времени отклика, а данные "
        "отчёта — рост очереди при 0,7;",
        "– граница устойчивости: P~hit~ > 1 − μ~o~/λ = 0,7;",
        "– при P~hit~ = 0,8 узкое место — edge-серверы (загрузка 0,833, вклад 7,5 из 12,5 мс);",
        "– рекомендация: P~hit~ ≥ 0,75–0,8.",
    ], size=18, color=INK, spacing=1.2, after=12)
    rect(s, 0.6, 5.9, 12.13, 0.9, LIGHT, radius=True)
    textbox(s, 0.85, 6.02, 11.7, 0.7,
            "Цель работы достигнута: все пункты задания выполнены, модель проверена аналитически.",
            size=17, color=DARK, bold=True)
    notes(s, "Итог: аналитика и модель совпали, гистограммы и диаграммы подтверждают поведение "
             "системы. Главный практический результат — требование P_hit больше 0,7, "
             "рекомендуемый запас 0,75–0,8. Спасибо за внимание, готов ответить на вопросы.")

    prs.save(OUT)
    print("Сохранено:", OUT, "слайдов:", len(prs.slides))


if __name__ == "__main__":
    main()
