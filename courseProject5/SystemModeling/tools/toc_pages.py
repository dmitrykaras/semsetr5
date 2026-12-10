"""Определение номеров страниц заголовков по PDF-файлу работы.

Используется для пересборки содержания с правильными номерами страниц.
"""

import json
import os
import re
import sys

import pypdf

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(text):
    text = text.replace("\u00ad", "")
    return re.sub(r"\s+", "", text)


def main(pdf_path):
    with open(os.path.join(BASE, "tools", "headings.json"), encoding="utf-8") as f:
        headings = json.load(f)
    reader = pypdf.PdfReader(pdf_path)
    pages = [norm(page.extract_text() or "") for page in reader.pages]
    result = {}
    missing = []
    for level, text in headings:
        key = norm(text)[:45]
        for index in range(3, len(pages)):
            if key in pages[index]:
                result[text] = index + 1
                break
        else:
            missing.append(text)
    with open(os.path.join(BASE, "tools", "toc_pages.json"), "w",
              encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("страниц:", len(pages), "| найдено заголовков:", len(result),
          "из", len(headings))
    for text, page in result.items():
        print(f"  {page:>3}  {text[:70]}")
    if missing:
        print("НЕ НАЙДЕНЫ:", missing)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
