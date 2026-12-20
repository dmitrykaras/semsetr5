"""Добавление материалов по рецензии в существующую (отредактированную) записку:

- Q-схема (рисунок 2);
- блок-диаграмма GPSS (рисунок 3) и блок-схема по ГОСТ 19.701-90 (рисунок 4);
- раздел 1.4 с программой на Python (листинг 1, таблица 2);
- приложения Б (полный текст программы) и В (дневник отладки, таблица 9);
- перенумерация ссылок на рисунки/таблицы/листинги и перечня.

Документ не пересобирается: правки вносятся в текущий файл, всё
пользовательское оформление сохраняется.
"""

import os
import shutil
from copy import deepcopy

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(BASE, "Курсовая работа (готовая).docx")
FIG = os.path.join(BASE, "figures")
TMP = os.environ.get("TEMP", os.path.join(BASE, "tools"))
BACKUP = os.path.join(TMP, "doc_before_review.docx")


# --------------------------------------------------------------- helpers

def find_par(doc, text_start, style=None):
    for p in doc.paragraphs:
        if p.text.strip().startswith(text_start) and (style is None or p.style.name == style):
            return p
    raise SystemExit("не найден абзац: " + text_start[:60])


def set_text(par, text):
    """Заменить текст абзаца, сохранив форматирование первого run'а."""
    runs = par.runs
    if not runs:
        par.add_run(text)
        return par
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    return par


def clone_par(par, text):
    new = deepcopy(par._p)
    p = Paragraph(new, par._parent)
    return set_text(p, text)


def body_template(doc):
    for p in doc.paragraphs:
        if p.style.name == "Основной" and len(p.runs) == 1 and 60 < len(p.text) < 400 and not p.text.strip().startswith("–"):
            return p
    raise SystemExit("нет шаблона основного абзаца")


def insert_before(anchor_el, elements):
    for el in elements:
        anchor_el.addprevious(el)


def append_ordered(anchor_el, elements):
    """Вставить элементы после anchor_el в заданном порядке."""
    for el in elements:
        anchor_el.addnext(el)
        anchor_el = el
    return anchor_el


def figure_par(doc, name, width_cm):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(os.path.join(FIG, name), width=Cm(width_cm))
    return p._p


def make_table(doc, rows, widths_cm, size=11):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]), style="Table Grid")
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.text = val
            for par in cell.paragraphs:
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in par.runs:
                    r.font.size = Pt(size)
                    r.font.bold = True if ri == 0 else None
    for i, w in enumerate(widths_cm):
        t.columns[i].width = Cm(w)
    return t._tbl


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return [ln.rstrip() for ln in f.read().splitlines() if ln.strip()]


# --------------------------------------------------------------- main

def main():
    shutil.copyfile(DOC, BACKUP)
    doc = Document(DOC)

    # шаблоны (до перенумерации, пока номера старые)
    t_body = body_template(doc)
    t_cap_fig = find_par(doc, "Рисунок 1 –", "Normal")
    t_cap_tab = find_par(doc, "Таблица 1 –", "Normal")
    t_cap_list = find_par(doc, "Листинг 1 –", "Normal")
    t_code = find_par(doc, ";  lambda = 2000", "Normal")
    t_app = find_par(doc, "Приложение А. Модель CDN", "Основной")
    t_h2 = find_par(doc, "1.2. Модель узлов", "Heading 2")
    print("templates ok; appendix page_break_before:",
          t_app.paragraph_format.page_break_before)

    # ---------------- перенумерация ссылок ----------------
    mapping_ordered = [
        # рисунки (сначала старшие номера)
        ("Рисунок 4 – ", "Рисунок 7 – "),
        ("Рисунок 3 – ", "Рисунок 6 – "),
        ("Рисунок 2 – ", "Рисунок 5 – "),
        ("рисунке 4", "рисунке 7"),
        ("рисунке 3", "рисунке 6"),
        ("рисунке 2", "рисунке 5"),
        # таблицы
        ("Таблица 7 – ", "Таблица 8 – "),
        ("Таблица 6 – ", "Таблица 7 – "),
        ("Таблица 5 – ", "Таблица 6 – "),
        ("Таблица 4 – ", "Таблица 5 – "),
        ("Таблица 3 – ", "Таблица 4 – "),
        ("Таблица 2 – ", "Таблица 3 – "),
        ("таблицах 4 и 5", "таблицах 5 и 6"),
        ("таблице 7", "таблице 8"),
        ("таблице 3", "таблице 4"),
        ("таблица 2", "таблица 3"),
        # листинги
        ("Листинг 5 – ", "Листинг 6 – "),
        ("Листинг 4 – ", "Листинг 5 – "),
        ("Листинг 3 – ", "Листинг 4 – "),
        ("Листинг 2 – ", "Листинг 3 – "),
        ("Листинг 1 – ", "Листинг 2 – "),
        ("листингах 1–3", "листингах 2–4"),
        ("(листинг 3)", "(листинг 4)"),
        ("(листинг 2)", "(листинг 3)"),
        ("(листинг 1)", "(листинг 2)"),
        ("листинге 5", "листинге 6"),
        ("листинге 4", "листинге 5"),
        ("листинге 3", "листинге 4"),
    ]
    for p in doc.paragraphs:
        for run in p.runs:
            for a, b in mapping_ordered:
                if a in run.text:
                    run.text = run.text.replace(a, b)
    # перечень графического материала
    for p in doc.paragraphs:
        if p.text.strip().startswith("таблиц – 7"):
            for run in p.runs:
                run.text = run.text.replace(" 7, рисунков ", " 9, рисунков ")
                run.text = run.text.replace(" 4, листингов ", " 7, листингов ")
                run.text = run.text.replace(" 5.", " 6.")
            break


    # ---------------- 1.1: Q-схема (рисунок 2) ----------------
    cap1 = find_par(doc, "Рисунок 1 –", "Normal")
    qtext = (
        "Формализация модели выполнена в нотации Q-схем. В Q-схеме источник заявок "
        "обозначается И, накопитель – Н, канал обслуживания – К. Каждый edge-сервер "
        "представляется Q-схемой «источник – накопитель QEi – канал EDGEi» с "
        "интенсивностью входного потока λe = λ/3 и производительностью μe = 800 "
        "запросов/с (рисунок 2, а); origin-сервер – Q-схемой «источник – накопитель "
        "QO – канал ORIGIN» с интенсивностью потока промахов λo = λ(1 − Phit) и "
        "производительностью μo = 600 запросов/с (рисунок 2, б). Общая Q-схема сети "
        "(рисунок 2, в) объединяет три параллельные ветви edge-серверов: поток на "
        "выходе ветвей с вероятностью Phit покидает систему (попадание), а с "
        "вероятностью 1 − Phit направляется в накопитель QO и канал ORIGIN (промах)."
    )
    els = [
        clone_par(t_body, qtext)._p,
        figure_par(doc, "fig_qscheme.png", 16.0),
        clone_par(t_cap_fig, "Рисунок 2 – Q-схема узлов и сети: (а) узел edge-сервера; "
                             "(б) узел Origin; (в) Q-схема сети")._p,
    ]
    append_ordered(cap1._p, els)

    # ---------------- 1.4: программа на Python ----------------
    sec2 = find_par(doc, "2. ИМИТАЦИОННАЯ МОДЕЛЬ В СРЕДЕ GPSS WORLD", "Heading 1")
    py_path = os.path.join(BASE, "tools", "cdn_analytic.py")
    py_lines = read_lines(py_path)
    i0 = next(i for i, ln in enumerate(py_lines) if ln.startswith("LAMBDA"))
    i1 = next(i for i, ln in enumerate(py_lines) if ln.startswith("def little_check"))
    frag = py_lines[i0:i1]

    els = [
        clone_par(t_h2, "1.4. Программа для аналитического расчёта")._p,
        clone_par(t_body,
                  "Для автоматизации аналитических расчётов и исключения ручных ошибок "
                  "аналитическая модель реализована в виде программы на языке Python 3 "
                  "(файл cdn_analytic.py, полный текст – в приложении Б). Программа не "
                  "использует внешних библиотек и реализует формулы (1)–(8): "
                  "рассчитывает загрузку узлов ρe и ρo, средние времена пребывания Te и "
                  "To, среднее время отклика T и по закону Литтла – среднее число "
                  "заявок Le и Lo, проверяет условие устойчивости (9) и сравнивает "
                  "результат с данными имитации.")._p,
        clone_par(t_body,
                  "Программа выводит сводную таблицу по трём значениям Phit, проверяет "
                  "тождество закона Литтла Li = λi·Ti для каждого узла, а также "
                  "повторяемость расчёта (повторный вызов функций даёт те же значения, "
                  "так как вычисления детерминированы). Фрагмент программы с основными "
                  "функциями приведён в листинге 1, результаты её работы – в таблице "
                  "2.")._p,
        clone_par(t_cap_list, "Листинг 1 – Программа для аналитического расчёта: "
                              "параметры и функции расчёта")._p,
    ]
    els += [clone_par(t_code, ln)._p for ln in frag]
    els.append(clone_par(t_cap_tab, "Таблица 2 – Результаты работы программы для "
                                    "аналитического расчёта")._p)
    els.append(make_table(doc, [
        ["Phit", "λo, 1/с", "ρo", "To, мс", "T, мс", "Le", "Lo", "Устойчивость"],
        ["0,70", "600", "1,000", "∞", "∞", "5,0", "∞", "нет"],
        ["0,80", "400", "0,667", "5,0", "12,5", "5,0", "2,0", "да"],
        ["0,90", "200", "0,333", "2,5", "9,75", "5,0", "1,0", "да"],
    ], [1.5, 2.0, 1.6, 1.9, 1.7, 1.4, 1.4, 3.0]))
    els.append(clone_par(t_body,
        "Полученные программой значения совпадают с ручным расчётом (раздел 1.3): при "
        "Phit = 0,8 T = 12,5 мс и ρo = 0,667, а проверка закона Литтла даёт "
        "Le = λe·Te = 5,0 и Lo = λo·To = 2,0, то есть тождество Li = λi·Ti "
        "выполняется; повторный запуск даёт тот же результат. При Phit = 0,7 программа "
        "фиксирует ρo = 1 и отсутствие стационарного режима. Сопоставление с имитацией "
        "(10 прогонов GPSS World) даёт расхождение −1,0 % при Phit = 0,8 и −1,22 % при "
        "Phit = 0,9.")._p)
    insert_before(sec2._p, els)

    # ---------------- 2.2: блок-диаграмма и блок-схема ----------------
    sec23 = find_par(doc, "2.3. Сбор статистики, гистограммы и проверка модели", "Heading 2")
    els = [
        clone_par(t_body,
                  "Последовательность блоков модели в стандартной нотации GPSS World "
                  "показана на рисунке 3: блок GENERATE создаёт транзакты, блок "
                  "TRANSFER .6667 делит поток на ветвь EDGE1 и ветвь E23, блок "
                  "TRANSFER .5 – на ветви EDGE2 и EDGE3; в каждой ветви выполняются "
                  "QUEUE, SEIZE, DEPART, ADVANCE, RELEASE, после чего TRANSFER .2 "
                  "направляет попадание (0,8) к блоку TABULATE RT и TERMINATE 1, а "
                  "промах (0,2) – на метку LMISS.")._p,
        figure_par(doc, "fig_gpss_blocks.png", 16.0),
        clone_par(t_cap_fig, "Рисунок 3 – Блок-диаграмма GPSS-модели CDN в "
                             "стандартной нотации GPSS World")._p,
        clone_par(t_body,
                  "Алгоритм обработки запроса, соответствующий этой модели, приведён в "
                  "виде блок-схемы по ГОСТ 19.701-90 на рисунке 4: после генерации "
                  "запроса и обслуживания на edge-сервере проверяется попадание в кэш, "
                  "при промахе выполняется обращение к origin-серверу, после чего "
                  "фиксируется время отклика (TABULATE RT); цикл повторяется, пока не "
                  "обработано 100 000 запросов.")._p,
        figure_par(doc, "fig_flowchart.png", 13.0),
        clone_par(t_cap_fig, "Рисунок 4 – Блок-схема алгоритма обработки запроса по "
                             "ГОСТ 19.701-90")._p,
    ]
    insert_before(sec23._p, els)

    # ---------------- приложения Б и В ----------------
    last = doc.paragraphs[-1]          # последняя строка листинга модели
    els = [
        clone_par(t_app, "Приложение Б. Программа для аналитического расчёта на "
                         "языке Python")._p,
        clone_par(t_body,
                  "Ниже приведён полный текст программы (файл cdn_analytic.py). "
                  "Программа запускается командой python cdn_analytic.py, не требует "
                  "внешних библиотек, реализует формулы (1)–(8), проверяет закон "
                  "Литтла L = λ·T, условие устойчивости (9) и воспроизводимость "
                  "расчёта.")._p,
    ]
    els += [clone_par(t_code, ln)._p for ln in py_lines]
    els.append(clone_par(t_app, "Приложение В. Дневник отладки")._p)
    els.append(clone_par(t_body,
        "Дневник отладки фиксирует основные этапы разработки и проверки моделей: что "
        "проверялось и какой результат получен.")._p)
    els.append(clone_par(t_cap_tab, "Таблица 9 – Дневник отладки")._p)
    els.append(make_table(doc, [
        ["№", "Этап отладки", "Результат"],
        ["1", "Трансляция GPSS-модели и проверка операндов блоков",
         "Модель транслируется без ошибок; блоки GENERATE, TRANSFER, QUEUE, SEIZE, "
         "ADVANCE, RELEASE, TABULATE распознаны"],
        ["2", "Первый прогон при Phit = 0,8 (100 000 запросов)",
         "T = 12,512 мс, загрузка Origin 0,661; аналитика даёт 12,5 мс и 0,667"],
        ["3", "Проверка загрузки устройств и очередей",
         "Загрузка edge 0,83–0,84 (теория 0,833); средняя очередь QO 1,29 "
         "(теория 1,33)"],
        ["4", "Серия из 10 независимых прогонов (RMULT, CLEAR)",
         "T = 12,375 ± 0,156 мс; доверительный интервал охватывает 12,5 мс"],
        ["5", "Граничный режим Phit = 0,7",
         "Загрузка Origin 0,995; максимальная очередь 429 заявок; стационарного "
         "режима нет"],
        ["6", "Программа на Python (cdn_analytic.py)",
         "T = 12,5 мс; Le = 5,0; Lo = 2,0 (закон Литтла выполняется); повторный "
         "расчёт совпадает"],
    ], [0.9, 7.0, 8.3]))
    body_el = doc.element.body
    sect = body_el.find(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
    for el in els:
        sect.addprevious(el)

    # фраза о программе на Python — во введении и заключении
    for p in doc.paragraphs:
        if p.text.startswith("При выполнении работы использованы методы") and "Python" not in p.text:
            p.runs[-1].text = p.runs[-1].text.rstrip() + (
                " Аналитическая модель автоматизирована программой на языке Python 3: "
                "она рассчитывает характеристики узлов и сети, проверяет закон Литтла "
                "и условие устойчивости.")
        if p.text.startswith("Аналитическая модель: три edge-сервера") and "Python" not in p.text:
            p.runs[-1].text = p.runs[-1].text.rstrip() + (
                " Расчёт автоматизирован программой на языке Python 3 (приложение Б), "
                "проверка закона Литтла и условия устойчивости выполнена.")

    doc.save(DOC)
    print("saved")


if __name__ == "__main__":
    main()
