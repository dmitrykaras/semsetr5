"""Сборка итогового документа.

Проходы:
  1) черновой — чтобы посчитать фактическое число таблиц, рисунков и листингов;
  2) с картой страниц из PDF (report/toc.json) — финальная вёрстка содержания.
"""
from __future__ import annotations

import json
import os
import sys

import back
import ch1
import ch2
import ch3
import front
import intro
from helpers import Ctx, new_document, page_footer

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("REPORT_OUT") or os.path.join(
    os.path.dirname(BASE), "Курсовая работа (итог).docx")


def build_document(toc_pages: dict[str, int] | None = None,
                   counts: tuple[int, int, int] = (0, 0, 0)):
    doc = new_document()
    ctx = Ctx(doc, toc_pages)
    front.build_title(ctx)
    front.build_task(ctx, *counts)
    front.build_toc(ctx)
    page_footer(doc)
    intro.build(ctx)
    ch1.build(ctx)
    ch2.build(ctx)
    ch3.build(ctx)
    back.build(ctx)
    doc.core_properties.title = ("Проектирование системы продажи железнодорожных "
                                 "билетов на MongoDB и сравнение с PostgreSQL")
    doc.core_properties.author = "Д.А. Карась"
    doc.core_properties.subject = ("Курсовая работа по дисциплине «Базы данных "
                                   "и управление данными»")
    return doc, ctx


def main() -> None:
    toc_path = sys.argv[1] if len(sys.argv) > 1 else ""
    toc = {}
    if toc_path and os.path.exists(toc_path):
        with open(toc_path, encoding="utf-8") as f:
            toc = json.load(f)

    _, probe = build_document(toc)
    counts = (probe.tables, probe.figures, probe.listings)
    print(f"Таблиц: {counts[0]}, рисунков: {counts[1]}, листингов: {counts[2]}")
    doc, _ = build_document(toc, counts)
    doc.save(OUT)
    print("Сохранено:", OUT)


if __name__ == "__main__":
    main()
