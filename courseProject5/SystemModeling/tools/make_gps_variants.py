"""Генерация текстов GPSS-модели для серий прогонов.

Берёт CDN.GPS, заменяет строку START на последовательность
RMULT/START/CLEAR и сохраняет варианты:
  base10.txt  — P_hit = 0,8, 10 прогонов;
  p09_10.txt  — P_hit = 0,9, 10 прогонов;
  p07_10.txt  — P_hit = 0,7, 10 прогонов;
  base1.txt   — P_hit = 0,8, один прогон.
"""

import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "gpss_run")
os.makedirs(OUT, exist_ok=True)


def model_text(p_hit, runs, single=False):
    with open(os.path.join(BASE, "CDN.GPS"), encoding="utf-8") as f:
        lines = [l.rstrip("\n") for l in f]
    # убираем строку START и следующие за ней
    while lines and "START" not in lines[-1]:
        lines.pop()
    if lines and "START" in lines[-1]:
        lines.pop()
    miss = {0.7: ".3", 0.8: ".2", 0.9: ".1"}[p_hit]
    lines = [l.replace("TRANSFER .2,,LMISS", "TRANSFER " + miss + ",,LMISS") for l in lines]
    text = "\n".join(lines).rstrip() + "\n"
    if single:
        text += "\n        START   100000\n"
        return text
    out = []
    for k in range(runs):
        s = 1000 + k * 73
        seeds = ",".join(str(s + i) for i in range(7))
        out.append("        RMULT   " + seeds)
        out.append("        START   100000")
        out.append("        CLEAR")
    out.pop()  # последний CLEAR не нужен
    text += "\n" + "\n".join(out) + "\n"
    return text


def main():
    with open(os.path.join(OUT, "base1.txt"), "w", encoding="utf-8") as f:
        f.write(model_text(0.8, 0, single=True))
    for name, p in (("base10", 0.8), ("p09_10", 0.9), ("p07_10", 0.7)):
        with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(model_text(p, 10))
    print("ok")


if __name__ == "__main__":
    main()
