"""Добавление слайда с объектом, предметом и методами исследования.

Слайд-донор (2-й) копируется целиком, поэтому оформление полностью
совпадает с остальной презентацией. Затем во всех слайдах обновляются
номера страниц.
"""

import os
from copy import deepcopy

from pptx import Presentation

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX = os.path.join(BASE, "Презентация — Моделирование CDN.pptx")


def find_shape(slide, prefix):
    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip().startswith(prefix):
            return sh
    raise SystemExit("Не найден элемент: " + prefix)


def set_lines(shape, lines):
    tf = shape.text_frame
    first = tf.paragraphs[0]._p
    tmpl = deepcopy(first)
    for p in list(tf.paragraphs):
        p._p.getparent().remove(p._p)
    for line in lines:
        newp = deepcopy(tmpl)
        tf._txBody.append(newp)
        par = tf.paragraphs[-1]
        runs = list(par.runs)
        if not runs:
            par.add_run().text = line
            continue
        runs[0].text = line
        for r in runs[1:]:
            r._r.getparent().remove(r._r)


def main():
    prs = Presentation(PPTX)
    src = prs.slides[1]

    # --- новый слайд с тем же оформлением: копируем все фигуры слайда-донора ---
    new = prs.slides.add_slide(src.slide_layout)
    for shp in list(new.shapes):
        shp._element.getparent().remove(shp._element)
    for shp in src.shapes:
        new.shapes._spTree.append(deepcopy(shp._element))

    # переносим новый слайд на позицию 3 (после «Цель и задачи»)
    sld_ids = prs.slides._sldIdLst
    ids = list(sld_ids)
    sld_ids.remove(ids[-1])
    sld_ids.insert(2, ids[-1])

    # --- содержимое нового слайда ---
    set_lines(find_shape(new, "Цель и задачи"), ["Объект, предмет и методы исследования"])
    set_lines(find_shape(new, "Цель - определить"),
              ["Объект исследования – CDN-сеть из трёх edge-серверов и одного Origin-сервера."])
    set_lines(find_shape(new, "Задачи"), ["Предмет исследования"])
    bullets = find_shape(new, "– построить")
    set_lines(bullets, [
        "– среднее время отклика системы;",
        "– загрузка Origin-сервера;",
        "– зависимость среднего времени отклика от вероятности попадания в кэш Phit.",
    ])
    bullets.height = int(1.3 * 914400)

    # компактнее: сам блок «Объект» и его текст
    for sh in new.shapes:
        if sh.shape_type == 1 and not sh.text_frame.text.strip() and sh.height > 500000:
            sh.top = int(1.45 * 914400)
            sh.height = int(0.9 * 914400)
    box_text = find_shape(new, "Объект исследования")
    box_text.top = int(1.5 * 914400)
    box_text.height = int(0.6 * 914400)

    # сдвигаем заголовок «Предмет исследования» и его список
    heading_src = find_shape(new, "Предмет исследования")
    heading_src.top = int(2.45 * 914400)
    bullets.top = int(2.85 * 914400)

    # методы исследования: копии заголовка и списка
    bullets_src = find_shape(new, "– среднее время отклика")

    h2 = deepcopy(heading_src._element)
    new.shapes._spTree.append(h2)
    h2_shape = new.shapes[-1]
    h2_shape.top = int(4.2 * 914400)
    set_lines(h2_shape, ["Методы исследования"])

    b2 = deepcopy(bullets_src._element)
    new.shapes._spTree.append(b2)
    b2_shape = new.shapes[-1]
    b2_shape.top = int(4.6 * 914400)
    b2_shape.height = int(0.95 * 914400)
    set_lines(b2_shape, [
        "– теория массового обслуживания: M/M/1, теорема Джексона, закон Литтла;",
        "– имитационное моделирование в среде GPSS World и сравнение с аналитикой.",
    ])

    # практическая значимость — строка внизу, как на слайде «Исходные данные»
    b3 = deepcopy(bullets_src._element)
    new.shapes._spTree.append(b3)
    b3_shape = new.shapes[-1]
    b3_shape.top = int(5.55 * 914400)
    b3_shape.height = int(0.25 * 914400)
    set_lines(b3_shape, [
        "Практическая значимость – рекомендации по выбору Phit и определению узкого места системы."])
    for par in b3_shape.text_frame.paragraphs:
        for r in par.runs:
            r.font.size = 15 * 12700

    # заметки докладчика (если в шаблоне заметок есть текстовое поле)
    try:
        tf = new.notes_slide.notes_text_frame
        if tf is not None:
            tf.text = (
                "Объект исследования — CDN-сеть из трёх edge-серверов и одного Origin-сервера. "
                "Предмет — характеристики её производительности: среднее время отклика и загрузка "
                "Origin, а также влияние вероятности попадания в кэш. Методы — теория массового "
                "обслуживания (M/M/1, теорема Джексона, закон Литтла), имитационное моделирование "
                "в GPSS World и сравнение с аналитикой."
            )
    except Exception:
        pass

    # --- перенумерация страниц ---
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            t = sh.text_frame.text.strip()
            if t.isdigit() and len(t) <= 2 and sh.top is not None and sh.top > 6.5 * 914400:
                par = sh.text_frame.paragraphs[0]
                if par.runs:
                    par.runs[0].text = str(i)
                    for r in par.runs[1:]:
                        r._r.getparent().remove(r._r)

    prs.save(PPTX)
    print("saved, slides:", len(prs.slides))


if __name__ == "__main__":
    main()
