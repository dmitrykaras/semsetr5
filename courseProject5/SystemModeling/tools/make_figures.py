"""Построение рисунков для курсовой работы (PIL, без внешних зависимостей).

Рисунок 1 — схема CDN и модель массового обслуживания.
Рисунок 2 — зависимость среднего времени отклика от вероятности попадания в кэш.
"""

import csv
import math
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(BASE, "results")
FIGURES = os.path.join(BASE, "figures")
os.makedirs(FIGURES, exist_ok=True)

FONT_REG = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
S = 2  # коэффициент суперсэмплинга

INK = (28, 32, 40)
BLUE = (33, 76, 132)
LIGHT_BLUE = (226, 235, 246)
GRAY = (110, 116, 126)
GRID = (223, 226, 231)
RED = (190, 52, 40)
GREEN = (36, 120, 74)


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, max(8, int(round(size * S))))


def text(d, xy, s, size=22, bold=False, fill=INK, anchor="la"):
    d.text((xy[0] * S, xy[1] * S), s, font=font(size, bold), fill=fill, anchor=anchor)


def rich_text(d, xy, parts, size=21, bold=False, fill=INK, anchor="lm"):
    """Рисует строку из фрагментов (текст, признак_нижнего_индекса) подряд."""
    x, y = xy
    for frag, is_sub in parts:
        fs = size * 0.62 if is_sub else size
        f = font(fs, bold)
        dy = size * 0.30 if is_sub else 0.0
        d.text((x * S, (y + dy) * S), frag, font=f, fill=fill, anchor=anchor)
        x += d.textlength(frag, font=f) / S
    return x


def box(d, x0, y0, x1, y1, fill=LIGHT_BLUE, outline=BLUE, width=2.5, radius=10):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=radius * S,
                        fill=fill, outline=outline, width=int(width * S))


def line(d, xy0, xy1, color=INK, width=2.5, dash=None):
    x0, y0 = xy0
    x1, y1 = xy1
    w = max(1, int(width * S))
    if dash is None:
        d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=color, width=w)
        return
    total = math.hypot(x1 - x0, y1 - y0)
    if total == 0:
        return
    step = 0.0
    while step < total:
        a = step / total
        b = min((step + dash) / total, 1.0)
        d.line([(x0 + (x1 - x0) * a) * S, (y0 + (y1 - y0) * a) * S,
                (x0 + (x1 - x0) * b) * S, (y0 + (y1 - y0) * b) * S], fill=color, width=w)
        step += dash * 2


def arrow(d, xy0, xy1, color=INK, width=2.5, head=13, dash=None):
    line(d, xy0, xy1, color, width, dash)
    ang = math.atan2(xy1[1] - xy0[1], xy1[0] - xy0[0])
    w = max(1, int(width * S))
    for sign in (1, -1):
        a = ang + sign * math.radians(26)
        d.line([xy1[0] * S, xy1[1] * S,
                (xy1[0] - head * math.cos(a)) * S, (xy1[1] - head * math.sin(a)) * S],
               fill=color, width=w)


def read_keyvalues():
    values = {}
    with open(os.path.join(RESULTS, "keyvalues.txt"), encoding="utf-8") as f:
        for row in f:
            row = row.strip()
            if "=" in row:
                k, v = row.split("=", 1)
                values[k] = v
    return values


def read_curve():
    points = []
    with open(os.path.join(RESULTS, "curve.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            t = row["T_an_ms"]
            points.append((float(row["P_hit"]), None if t == "inf" else float(t)))
    return points


def figure_scheme():
    W, H = 1240, 660
    img = Image.new("RGB", (W * S, H * S), "white")
    d = ImageDraw.Draw(img)

    # --- блок клиентов ---
    box(d, 40, 250, 215, 395, fill=(238, 238, 240), outline=GRAY)
    text(d, (127, 276), "Клиенты", 25, True, anchor="mm")
    text(d, (127, 308), "λ = 2000", 22, anchor="mm")
    text(d, (127, 334), "запросов/с", 20, anchor="mm")
    text(d, (127, 364), "входной поток", 17, fill=GRAY, anchor="mm")

    # --- edge-серверы ---
    edge_x0, edge_x1 = 400, 700
    edge_centers = [110, 315, 520]
    for i, cy in enumerate(edge_centers):
        box(d, edge_x0, cy - 60, edge_x1, cy + 60)
        text(d, ((edge_x0 + edge_x1) / 2, cy - 38), f"Edge-сервер {i + 1}", 23, True, anchor="mm")
        text(d, ((edge_x0 + edge_x1) / 2, cy - 13), "СМО M/M/1, очередь FIFO", 17, fill=GRAY, anchor="mm")
        text(d, ((edge_x0 + edge_x1) / 2, cy + 12), "μ = 800 запросов/с", 20, anchor="mm")
        rich_text(d, ((edge_x0 + edge_x1) / 2 - 76, cy + 38),
                  [("кэш: P", False), ("hit", True), (" = 0,8", False)], size=19)

    # --- origin ---
    box(d, 930, 250, 1180, 390, fill=(232, 242, 233), outline=GREEN)
    text(d, (1055, 276), "Origin-сервер", 23, True, anchor="mm")
    text(d, (1055, 301), "СМО M/M/1", 17, fill=GRAY, anchor="mm")
    text(d, (1055, 327), "μ = 600 запросов/с", 20, anchor="mm")
    text(d, (1055, 360), "источник контента", 17, fill=GRAY, anchor="mm")

    # --- клиенты -> edge ---
    bus1 = 315
    arrow(d, (215, 322), (bus1, 322))
    line(d, (bus1, edge_centers[0]), (bus1, edge_centers[-1]))
    for cy in edge_centers:
        arrow(d, (bus1, cy), (edge_x0, cy))
    text(d, (228, 298), "запросы", 17, fill=GRAY)

    # --- edge <-> origin ---
    bus2 = 740
    for cy in edge_centers:
        line(d, (edge_x1, cy), (bus2, cy))
    line(d, (bus2, edge_centers[0]), (bus2, edge_centers[-1]))
    arrow(d, (bus2, 292), (930, 292), RED, 2.2, dash=9)
    arrow(d, (930, 352), (bus2, 352), BLUE, 2.2, dash=9)

    rich_text(d, (760, 252), [("промах: ", False), ("(1 − P", False), ("hit", True), (")·λ", False)],
              size=18, fill=RED)
    text(d, (760, 372), "ответ клиенту", 18, fill=BLUE)

    # --- пояснения ---
    rich_text(d, (930, 432), [("t", False), ("net", True), (" = 10 мс — время передачи", False)], size=18)
    text(d, (930, 458), "между edge- и origin-сервером", 18, fill=GRAY)
    text(d, (930, 480), "в одну сторону; при промахе", 18, fill=GRAY)
    text(d, (930, 502), "запрос и ответ проходят", 18, fill=GRAY)
    rich_text(d, (930, 524), [("канал дважды (2·t", False), ("net", True), (")", False)], size=18, fill=GRAY)

    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(FIGURES, "fig1_scheme.png")
    img.save(path, dpi=(220, 220))
    return path


def figure_chart(kv):
    W, H = 1240, 740
    left, right, top, bottom = 165, 1160, 55, 630
    img = Image.new("RGB", (W * S, H * S), "white")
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
        d.line([left * S, y * S, right * S, y * S], fill=GRID, width=2 * S)
        text(d, (left - 18, y), str(t), 21, anchor="rm", fill=GRAY)
    for p in [0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]:
        x = X(p)
        d.line([x * S, top * S, x * S, bottom * S], fill=(242, 243, 245), width=2 * S)
        text(d, (x, bottom + 14), ("%.2f" % p).replace(".", ","), 21, anchor="ma", fill=GRAY)

    d.line([left * S, top * S, left * S, bottom * S], fill=INK, width=int(2.5 * S))
    d.line([left * S, bottom * S, right * S, bottom * S], fill=INK, width=int(2.5 * S))

    # аналитическая кривая
    prev = None
    for p, t in read_curve():
        if t is not None and t <= ymax:
            pt = (X(p) * S, Y(t) * S)
            if prev is not None:
                d.line([prev[0], prev[1], pt[0], pt[1]], fill=BLUE, width=int(4 * S))
            prev = pt
        else:
            prev = None

    # асимптота P_hit = 0,7
    line(d, (X(0.70), top), (X(0.70), bottom), RED, 2, dash=7)
    rich_text(d, (X(0.70) + 14, top + 22),
              [("P", False), ("hit", True), (" = 0,7 — предел", False)], size=19, fill=RED, bold=True)
    rich_text(d, (X(0.70) + 14, top + 50),
              [("устойчивости (ρ", False), ("o", True), (" = 1)", False)], size=18, fill=RED)

    # точки имитации
    for p, key, dy in [(0.70, "sens.70", -28), (0.80, "sens.80", -34), (0.90, "sens.90", -30)]:
        mean = float(kv[key + ".mean_ms"])
        ci = float(kv[key + ".ci95_ms"])
        x = X(p)
        y = Y(mean)
        d.line([x * S, Y(mean - ci) * S, x * S, Y(mean + ci) * S], fill=RED, width=int(3 * S))
        for yy in (mean - ci, mean + ci):
            d.line([(x - 9) * S, Y(yy) * S, (x + 9) * S, Y(yy) * S], fill=RED, width=int(3 * S))
        r = 8
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=RED, outline="white",
                  width=int(2 * S))
        text(d, (x - 16, y + dy), ("%.2f" % mean).replace(".", ","), 19, fill=RED, anchor="rm")

    # подпись оси X
    xc = (left + right) / 2
    label = "Вероятность попадания в кэш P"
    w_label = d.textlength(label, font=font(23)) / S
    w_sub = d.textlength("hit", font=font(23 * 0.62)) / S
    x0 = xc - (w_label + w_sub) / 2
    text(d, (x0, H - 42), label, 23, anchor="lm")
    rich_text(d, (x0 + w_label, H - 42 + 7), [("hit", True)], size=23)

    # подпись оси Y (повёрнутая)
    label = Image.new("RGBA", (560 * S, 44 * S), (255, 255, 255, 0))
    ld = ImageDraw.Draw(label)
    ld.text((0, 0), "Среднее время отклика T, мс", font=font(23), fill=INK)
    label = label.rotate(90, expand=True)
    img.paste(label, (12 * S, int((top + bottom) / 2 * S - label.size[1] / 2)), label)

    # легенда (правый верхний угол)
    lx, ly = X(0.795), top + 52
    d.line([lx * S, ly * S, (lx + 52) * S, ly * S], fill=BLUE, width=int(4 * S))
    text(d, (lx + 64, ly - 12), "аналитическая модель (Джексон)", 19)
    d.ellipse([(lx + 12) * S, (ly + 32) * S, (lx + 28) * S, (ly + 48) * S], fill=RED)
    text(d, (lx + 40, ly + 22), "имитация: среднее по 10 реализациям", 19)
    text(d, (lx + 40, ly + 46), "(отрезки — 95 % доверительный интервал)", 17, fill=GRAY)

    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(FIGURES, "fig2_chart.png")
    img.save(path, dpi=(220, 220))
    return path


if __name__ == "__main__":
    values = read_keyvalues()
    print(figure_scheme())
    print(figure_chart(values))
