"""Титульный лист, задание и содержание."""
from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from helpers import Ctx, _set_run_font, new_section, para, toc_entry

THEME = ("Проектирование системы продажи железнодорожных билетов на MongoDB "
         "и сравнение с PostgreSQL")

# Единый список разделов: используется и для содержания, и для сверки заголовков.
STRUCTURE: list[tuple[int, str]] = [
    (1, "ВВЕДЕНИЕ"),
    (1, "1 ОПИСАНИЕ ИСПОЛЬЗУЕМЫХ ТЕХНОЛОГИЙ"),
    (2, "1.1 Язык Java и платформа Spring Boot"),
    (2, "1.2 PostgreSQL как реляционная СУБД"),
    (2, "1.3 MongoDB как документная СУБД"),
    (2, "1.4 Средства развёртывания и измерения"),
    (2, "1.5 Критерии сравнения"),
    (1, "2 ОПИСАНИЕ РЕАЛИЗАЦИИ ФУНКЦИОНАЛА"),
    (2, "2.1 Предметная область и модель данных PostgreSQL"),
    (2, "2.2 Схемы хранения MongoDB"),
    (2, "2.3 Объекты передачи данных и слой доступа"),
    (2, "2.4 Генератор данных и контроль идентичности"),
    (2, "2.5 Методика бенчмарка"),
    (1, "3 РЕЗУЛЬТАТЫ ЭКСПЕРИМЕНТАЛЬНОГО СРАВНЕНИЯ"),
    (2, "3.1 Условия эксперимента"),
    (2, "3.2 Размер базы данных"),
    (2, "3.3 Скорость загрузки"),
    (2, "3.4 Операции чтения"),
    (2, "3.5 Агрегация выручки"),
    (2, "3.6 Операции записи"),
    (2, "3.7 Влияние режима фиксации на диск"),
    (2, "3.8 Обсуждение результатов"),
    (2, "3.9 Ограничения и направления развития"),
    (1, "ЗАКЛЮЧЕНИЕ"),
    (1, "СПИСОК ЛИТЕРАТУРЫ"),
    (1, "ПРИЛОЖЕНИЯ"),
]


def _line(ctx: Ctx, text: str, size: float = 14, bold: bool = False, align=WD_ALIGN_PARAGRAPH.CENTER,
          space_after: float = 0) -> None:
    p = ctx.doc.add_paragraph()
    p.paragraph_format.alignment = align
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(space_after)
    _set_run_font(p.add_run(text), size=size, bold=bold)


def _blank(ctx: Ctx, n: int = 1, size: float = 14) -> None:
    for _ in range(n):
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        _set_run_font(p.add_run(" "), size=size)


def build_title(ctx: Ctx) -> None:
    _blank(ctx, 1)
    _line(ctx, "ФЕДЕРАЛЬНОЕ АГЕНТСТВО ЖЕЛЕЗНОДОРОЖНОГО ТРАНСПОРТА", 13, True)
    _blank(ctx, 1)
    _line(ctx, "Федеральное государственное бюджетное образовательное учреждение", 13)
    _line(ctx, "высшего образования", 13)
    _line(ctx, "«Петербургский государственный университет путей сообщения", 13, True)
    _line(ctx, "Императора Александра I»", 13, True)
    _line(ctx, "(ФГБОУ ВО ПГУПС)", 13, True)
    _blank(ctx, 2)

    for label, value in (("Факультет", "«Автоматизация и интеллектуальные технологии»"),
                         ("Кафедра", "«Информационные и вычислительные системы»")):
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        _set_run_font(p.add_run(label), size=13)
        _set_run_font(p.add_run("\t" + value), size=13)

    _blank(ctx, 5)
    _line(ctx, "КУРСОВАЯ РАБОТА", 20, True)
    _blank(ctx, 1)
    _line(ctx, "по дисциплине", 14)
    _line(ctx, "«Базы данных и управление данными»", 14, True)
    _blank(ctx, 1)
    _line(ctx, "на тему:", 14)
    _line(ctx, f"«{THEME}»", 14, True)
    _blank(ctx, 6)

    for line in ("Обучающийся  ________________  Д.А. Карась",
                 "Группа  ИВБ-411",
                 "Руководитель  ________________  А.Д. Хомоненко"):
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(3.2)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(8)
        _set_run_font(p.add_run(line), size=12)

    _blank(ctx, 3)
    _line(ctx, "Санкт-Петербург", 14)
    _line(ctx, "2026", 14)


def build_task(ctx: Ctx, tables: int, figures: int, listings: int) -> None:
    ctx.doc.add_page_break()
    _line(ctx, "Федеральное государственное бюджетное образовательное учреждение", 12)
    _line(ctx, "высшего образования", 12)
    _line(ctx, "«ПЕТЕРБУРГСКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ ПУТЕЙ СООБЩЕНИЯ", 12, True)
    _line(ctx, "ИМПЕРАТОРА АЛЕКСАНДРА I»", 12, True)
    _line(ctx, "(ФГБОУ ВО ПГУПС)", 12, True)
    _blank(ctx, 2)
    _line(ctx, "ЗАДАНИЕ", 16, True)
    _line(ctx, "на курсовой проект по дисциплине", 13)
    _line(ctx, "«Базы данных и управление данными»", 13, True)
    _blank(ctx, 1)

    p = ctx.doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.15
    _set_run_font(p.add_run("Тема: "), size=13, bold=True)
    _set_run_font(p.add_run(f"«{THEME}»"), size=13)

    p = ctx.doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(6)
    _set_run_font(p.add_run("Срок сдачи обучающимся законченной работы: до даты сдачи "
                            "экзамена по дисциплине."), size=13)

    _blank(ctx, 1)
    _line(ctx, "Исходные данные к работе", 13, True, WD_ALIGN_PARAGRAPH.LEFT)
    para(ctx, "Предметная область — продажа железнодорожных билетов: пассажиры, карты "
              "пассажиров, заказы и билеты трёх видов (дальнего следования, пригородные, "
              "багажные). Сравниваемые СУБД — PostgreSQL 16 и MongoDB 7. Приложение "
              "реализовано на Java 21 с использованием Spring Boot 3.5, Spring Data JPA, "
              "Spring Data MongoDB и Thymeleaf. Данные для экспериментов формируются "
              "детерминированным генератором (seed 42) в объёмах от 1 000 до 1 000 000 "
              "заказов. Развёртывание СУБД — Docker Compose.", size=13, indent=1.25)

    _line(ctx, "Содержание:", 13, True, WD_ALIGN_PARAGRAPH.LEFT)
    for i, (level, text) in enumerate(STRUCTURE):
        if level != 1:
            continue
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.line_spacing = 1.0
        _set_run_font(p.add_run(text.capitalize() if text.isupper() is False else text), size=12)

    _line(ctx, "Перечень графического материала", 13, True, WD_ALIGN_PARAGRAPH.LEFT)
    para(ctx, f"таблиц — {tables}, рисунков — {figures}, листингов — {listings}.",
         size=13, indent=0)
    _blank(ctx, 2)
    for line in ("Дата выдачи задания: «24» сентября 2026 г.",
                 "Руководитель:  ________________________  А.Д. Хомоненко",
                 "Задание принял к исполнению:  ________________________  Д.А. Карась"):
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        _set_run_font(p.add_run(line), size=12)


def build_toc(ctx: Ctx) -> None:
    new_section(ctx.doc)
    p = ctx.doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.5
    _set_run_font(p.add_run("СОДЕРЖАНИЕ"), size=16, bold=True)

    for level, text in STRUCTURE:
        toc_entry(ctx, level, text, ctx.toc_pages.get(text))
