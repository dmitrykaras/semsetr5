"""Поиск страниц разделов в PDF и сохранение карты для содержания."""
from __future__ import annotations

import json
import re
import sys

import fitz

from front import STRUCTURE


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def main(pdf_path: str) -> None:
    pdf = fitz.open(pdf_path)
    pages = [norm(p.get_text()) for p in pdf]
    lines = [[norm(x) for x in p.get_text().splitlines()] for p in pdf]

    toc_page = next((i for i, t in enumerate(pages) if "СОДЕРЖАНИЕ" in t), 2)

    result = {}
    for level, title in STRUCTURE:
        t = norm(title)
        found = None
        for i in range(toc_page + 1, len(lines)):
            if t in lines[i]:
                found = i + 1
                break
        if found is None:
            for i in range(toc_page + 1, len(pages)):
                if t in pages[i]:
                    found = i + 1
                    break
        result[title] = found
        if found is None:
            print(f"НЕ НАЙДЕНО: {title}", file=sys.stderr)

    out = sys.argv[2] if len(sys.argv) > 2 else "toc.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    print(f"Страниц в PDF: {len(pages)}")


if __name__ == "__main__":
    main(sys.argv[1])
