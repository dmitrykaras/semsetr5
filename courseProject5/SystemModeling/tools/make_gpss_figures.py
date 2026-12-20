"""Рисунки для GPSS-версии работы (гистограммы, диаграмма очереди, график)."""

import csv
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(BASE, "results")
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)

FONT_REG = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
S = 2

INK = (28, 32, 40)
BLUE = (33, 76, 132)
RED = (190, 52, 40)
GRAY = (110, 116, 126)
GRID = (223, 226, 231)


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, max(8, int(round(size * S))))


def text(d, xy, s, size=22, bold=False, fill=INK, anchor="la"):
    d.text((xy[0] * S, xy[1] * S), s, font=font(size, bold), fill=fill, anchor=anchor)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def nice_step(x):
    if x <= 0:
        return 1.0
    exp = 10 ** math.floor(math.log10(x))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if x <= m * exp:
            return m * exp
    return 10 * exp


def hist_figure(hist, labels, xlabel, ylabel, note, path, color=BLUE, width=1240, height=700):
    img = Image.new("RGB", (width * S, height * S), "white")
    d = ImageDraw.Draw(img)
    left, right, top, bottom = 110, width - 50, 70, height - 130
    n = len(hist)
    vmax = max(hist) if hist else 1
    if vmax <= 0:
        vmax = 1
    step = nice_step(vmax / 4.0)
    ymax = math.ceil(vmax * 1.06 / step) * step
    ticks = int(round(ymax / step))
    bar_w = (right - left) / n

    for i in range(1, ticks + 1):
        y = bottom - (bottom - top) * i / ticks
        d.line([left * S, y * S, right * S, y * S], fill=GRID, width=int(1.5 * S))
        val = step * i
        lab = str(int(val)) if abs(val - round(val)) < 1e-9 else f"{val:.1f}"
        text(d, (left - 14, y), lab, 20, anchor="rm", fill=GRAY)

    for i, v in enumerate(hist):
        x0 = left + i * bar_w + bar_w * 0.12
        x1 = left + (i + 1) * bar_w - bar_w * 0.12
        y0 = bottom - (bottom - top) * v / ymax
        d.rectangle([x0 * S, y0 * S, x1 * S, bottom * S], fill=color, outline=(255, 255, 255))

    d.line([left * S, top * S, left * S, bottom * S], fill=INK, width=int(2.5 * S))
    d.line([left * S, bottom * S, right * S, bottom * S], fill=INK, width=int(2.5 * S))

    # подписи границ классов: каждая вторая граница (шаг 10 мс)
    for i in range(0, n, 2):
        x = left + i * bar_w
        first = int(labels[i].split("–")[0])
        text(d, (x, bottom + 12), str(first), 18, anchor="ma", fill=GRAY)
    x = right
    text(d, (x, bottom + 12), str(int(labels[-1].split("–")[1])), 18, anchor="ma", fill=GRAY)

    text(d, ((left + right) / 2, height - 44), xlabel, 22, anchor="mm")
    lab = Image.new("RGBA", (560 * S, 40 * S), (255, 255, 255, 0))
    ld = ImageDraw.Draw(lab)
    ld.text((0, 0), ylabel, font=font(21), fill=INK)
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (10 * S, int((top + bottom) / 2 * S - lab.size[1] / 2)), lab)

    text(d, (left, 26), note, 20, fill=GRAY)
    img = img.resize((width, height), Image.LANCZOS)
    img.save(path, dpi=(220, 220))
    return path


def queue_figure(traces, path, width=1300, height=560):
    img = Image.new("RGB", (width * S, height * S), "white")
    d = ImageDraw.Draw(img)
    left, right, top, bottom = 110, width - 40, 60, height - 120

    def panel(x0, x1, trace, ymax, title, color):
        times = trace["times"]
        q = trace["qo"]
        # сглаживание — значения уже с шагом 50 мс; рисуем как есть
        tmax = times[-1] if times else 1
        step = nice_step(ymax / 4.0)
        ymax_n = math.ceil(ymax * 1.04 / step) * step
        ticks = int(round(ymax_n / step))
        for i in range(1, ticks + 1):
            y = bottom - (bottom - top) * i / ticks
            d.line([x0 * S, y * S, x1 * S, y * S], fill=GRID, width=int(1.5 * S))
            val = step * i
            lab = str(int(val)) if abs(val - round(val)) < 1e-9 else f"{val:.1f}"
            text(d, (x0 - 12, y), lab, 18, anchor="rm", fill=GRAY)
        pts = []
        for t, v in zip(times, q):
            x = x0 + (x1 - x0) * t / tmax
            y = bottom - (bottom - top) * min(v, ymax_n) / ymax_n
            pts.append((x * S, y * S))
        if len(pts) > 1:
            d.line(pts, fill=color, width=int(3 * S))
        d.line([x0 * S, top * S, x0 * S, bottom * S], fill=INK, width=int(2.5 * S))
        d.line([x0 * S, bottom * S, x1 * S, bottom * S], fill=INK, width=int(2.5 * S))
        text(d, ((x0 + x1) / 2, top - 34), title, 21, bold=True, anchor="mm")
        for frac, lab in ((0, "0"), (0.5, "25"), (1.0, "50")):
            x = x0 + (x1 - x0) * frac
            text(d, (x, bottom + 12), lab, 18, anchor="ma", fill=GRAY)
        text(d, ((x0 + x1) / 2, bottom + 46), "Модельное время, с", 20, anchor="mm")

    mid = (left + right) / 2
    panel(left + 60, mid - 20, traces["0.8"], 15, "P_hit = 0,8 (стационарный режим)", BLUE)
    panel(mid + 60, right - 20, traces["0.7"], 240, "P_hit = 0,7 (очередь растёт)", RED)

    lab = Image.new("RGBA", (520 * S, 40 * S), (255, 255, 255, 0))
    ld = ImageDraw.Draw(lab)
    ld.text((0, 0), "Длина очереди к Origin, заявок", font=font(21), fill=INK)
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (8 * S, int((top + bottom) / 2 * S - lab.size[1] / 2)), lab)

    img = img.resize((width, height), Image.LANCZOS)
    img.save(path, dpi=(220, 220))
    return path


def sensitivity_figure(sens, path):
    width, height = 1240, 740
    left, right, top, bottom = 165, 1160, 55, 630
    img = Image.new("RGB", (width * S, height * S), "white")
    d = ImageDraw.Draw(img)

    ymin, ymax = 4.0, 220.0
    xmin, xmax = 0.60, 0.95

    def X(p):
        return left + (p - xmin) / (xmax - xmin) * (right - left)

    def Y(t):
        lt = math.log10(max(t, ymin))
        return bottom - (lt - math.log10(ymin)) / (math.log10(ymax) - math.log10(ymin)) * (bottom - top)

    for t in [5, 10, 20, 50, 100, 200]:
        y = Y(t)
        d.line([left * S, y * S, right * S, y * S], fill=GRID, width=int(2 * S))
        text(d, (left - 18, y), str(t), 21, anchor="rm", fill=GRAY)
    for p in [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]:
        x = X(p)
        d.line([x * S, top * S, x * S, bottom * S], fill=(242, 243, 245), width=int(2 * S))
        text(d, (x, bottom + 14), ("%.2f" % p).replace(".", ","), 21, anchor="ma", fill=GRAY)

    d.line([left * S, top * S, left * S, bottom * S], fill=INK, width=int(2.5 * S))
    d.line([left * S, bottom * S, right * S, bottom * S], fill=INK, width=int(2.5 * S))

    # аналитическая кривая
    prev = None
    with open(os.path.join(RES, "curve.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            p = float(row["P_hit"])
            t = row["T_an_ms"]
            if t == "inf":
                prev = None
                continue
            t = float(t)
            if t <= ymax:
                pt = (X(p) * S, Y(t) * S)
                if prev is not None:
                    d.line([prev[0], prev[1], pt[0], pt[1]], fill=BLUE, width=int(4 * S))
                prev = pt
            else:
                prev = None

    # асимптота
    line_dash = [(X(0.70), top), (X(0.70), bottom)]
    d.line([line_dash[0][0] * S, line_dash[0][1] * S, line_dash[1][0] * S, line_dash[1][1] * S],
           fill=RED, width=int(2 * S))
    text(d, (X(0.70) + 14, top + 22), "P_hit = 0,7 — предел", 19, bold=True, fill=RED)
    text(d, (X(0.70) + 14, top + 50), "устойчивости (rho_o = 1)", 18, fill=RED)

    # точки GPSS
    for p, key in ((0.70, "0.7"), (0.80, "0.8"), (0.90, "0.9")):
        mean = sens[key]["mean"]
        ci = sens[key]["ci"]
        x = X(p)
        y = Y(mean)
        d.line([x * S, Y(mean - ci) * S, x * S, Y(mean + ci) * S], fill=RED, width=int(3 * S))
        for yy in (mean - ci, mean + ci):
            d.line([(x - 9) * S, Y(yy) * S, (x + 9) * S, Y(yy) * S], fill=RED, width=int(3 * S))
        r = 8
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=RED, outline="white",
                  width=int(2 * S))
        lab = ("%.2f" % mean).replace(".", ",")
        if p == 0.7:
            text(d, (x - 16, y - 30), lab, 19, fill=RED, anchor="rm")
        elif p == 0.8:
            text(d, (x - 16, y - 34), lab, 19, fill=RED, anchor="rm")
        else:
            text(d, (x - 16, y - 30), lab, 19, fill=RED, anchor="rm")

    # легенда
    lx, ly = X(0.795), top + 60
    d.line([lx * S, ly * S, (lx + 52) * S, ly * S], fill=BLUE, width=int(4 * S))
    text(d, (lx + 64, ly - 12), "аналитическая модель (Джексон)", 19)
    d.ellipse([(lx + 12) * S, (ly + 32) * S, (lx + 28) * S, (ly + 48) * S], fill=RED)
    text(d, (lx + 40, ly + 22), "GPSS-модель, среднее по 10 прогонам", 19)
    text(d, (lx + 40, ly + 46), "(отрезки — 95 % доверительный интервал)", 17, fill=GRAY)

    text(d, ((left + right) / 2, height - 42), "Вероятность попадания в кэш P_hit", 23, anchor="mm")
    lab = Image.new("RGBA", (560 * S, 44 * S), (255, 255, 255, 0))
    ld = ImageDraw.Draw(lab)
    ld.text((0, 0), "Среднее время отклика T, мс", font=font(23), fill=INK)
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (12 * S, int((top + bottom) / 2 * S - lab.size[1] / 2)), lab)

    img = img.resize((width, height), Image.LANCZOS)
    img.save(path, dpi=(220, 220))
    return path


def main():
    sens = load(os.path.join(RES, "gpss_sens.json"))

    sensitivity_figure(sens, os.path.join(FIG, "fig4_t_vs_phit.png"))
    print("figures done")


if __name__ == "__main__":
    main()
