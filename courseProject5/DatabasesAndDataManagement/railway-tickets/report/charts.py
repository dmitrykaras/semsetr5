"""Графики по summary.csv -> SVG (затем render_svg.py делает PNG).

Шрифты подобраны так, чтобы при вставке шириной 16 см подписи были не мельче 9 пт.
"""
from __future__ import annotations

import math
import os

import pandas as pd

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
SUMMARY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "analysis", "summary.csv")
FONT = "Times New Roman"

COLORS = {
    "pg_joined": "#1f4e79",
    "mongo_A_referenced": "#c00000",
    "mongo_B_embedded": "#2e7d32",
}
LABELS = {
    "pg_joined": "PostgreSQL",
    "mongo_A_referenced": "MongoDB A",
    "mongo_B_embedded": "MongoDB B",
}
SCALES = [1000, 10000, 100000, 1000000]
SCALE_LABELS = {1000: "1 тыс.", 10000: "10 тыс.", 100000: "100 тыс.", 1000000: "1 млн"}

TITLE = 36
TICK = 26
AXIS = 28
LEGEND = 26
VALUE = 24


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt(v: float) -> str:
    if v == 0:
        return "0"
    if v >= 1000:
        return f"{v:,.0f}".replace(",", " ")
    if v >= 100:
        return f"{v:,.0f}".replace(",", " ")
    if v >= 10:
        return f"{v:,.1f}".replace(".", ",").rstrip("0").rstrip(",")
    if v >= 1:
        return f"{v:,.2f}".replace(".", ",").rstrip("0").rstrip(",")
    return f"{v:,.3f}".replace(".", ",").rstrip("0").rstrip(",")


def nice_ticks(lo: float, hi: float, count: int = 6) -> list[float]:
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / (count - 1)
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        step = m * mag
        if raw <= step:
            break
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + step * 0.001:
        if v >= lo - step * 0.001:
            ticks.append(v)
        v += step
    return ticks


def log_ticks(lo: float, hi: float) -> list[float]:
    ticks = []
    p = math.floor(math.log10(lo))
    while 10 ** p <= hi * 1.01:
        v = 10 ** p
        if v >= lo * 0.99:
            ticks.append(v)
        p += 1
    return ticks


def line_chart(title: str, ylabel: str, series: dict[str, list[float | None]],
               logy: bool = False) -> str:
    w, h = 1340, 800
    ml, mr, mt, mb = 155, 300, 56, 125
    pw, ph = w - ml - mr, h - mt - mb

    all_vals = [v for ys in series.values() for v in ys if v is not None and v > 0]
    if logy:
        lo, hi = min(all_vals) * 0.7, max(all_vals) * 1.5
        yticks = log_ticks(lo, hi)

        def ypos(v):
            return mt + ph * (1 - (math.log10(v) - math.log10(lo)) /
                              (math.log10(hi) - math.log10(lo)))
    else:
        lo, hi = 0.0, max(all_vals) * 1.14
        yticks = nice_ticks(lo, hi, 6)

        def ypos(v):
            return mt + ph * (1 - (v - lo) / (hi - lo))

    def xpos(i):
        return ml + pw * (math.log10(SCALES[i]) - 3) / 3

    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}">\n<rect width="{w}" height="{h}" fill="#fff"/>\n')

    for t in yticks:
        y = ypos(t)
        s += (f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" '
              f'stroke="#dcdcdc" stroke-width="1.5"/>\n')
        s += (f'<text x="{ml-14}" y="{y+9:.1f}" font-family="{FONT}" font-size="{TICK}" '
              f'text-anchor="end">{fmt(t)}</text>\n')

    s += f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#333" stroke-width="2.5"/>\n'
    s += f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#333" stroke-width="2.5"/>\n'

    for i, sc in enumerate(SCALES):
        x = xpos(i)
        s += f'<line x1="{x:.1f}" y1="{mt+ph}" x2="{x:.1f}" y2="{mt+ph+8}" stroke="#333" stroke-width="2"/>\n'
        s += (f'<text x="{x:.1f}" y="{mt+ph+40}" font-family="{FONT}" font-size="{TICK}" '
              f'text-anchor="middle">{SCALE_LABELS[sc]}</text>\n')

    s += (f'<text x="{ml+pw/2}" y="{h-22}" font-family="{FONT}" font-size="{AXIS}" '
          f'text-anchor="middle">Число заказов</text>\n')
    s += (f'<text x="40" y="{mt+ph/2}" font-family="{FONT}" font-size="{AXIS}" '
          f'text-anchor="middle" transform="rotate(-90 40 {mt+ph/2})">{esc(ylabel)}</text>\n')

    for variant, ys in series.items():
        color = COLORS[variant]
        pts = [(xpos(i), ypos(v)) for i, v in enumerate(ys) if v is not None]
        if len(pts) > 1:
            path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            s += (f'<polyline points="{path}" fill="none" stroke="{color}" '
                  f'stroke-width="4" stroke-linejoin="round"/>\n')
        for x, y in pts:
            s += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#fff" '
                  f'stroke="{color}" stroke-width="4"/>\n')

    lx, ly = ml + pw + 34, mt + 6
    s += (f'<text x="{lx}" y="{ly}" font-family="{FONT}" font-size="{LEGEND}" '
          f'font-weight="bold">Обозначения</text>\n')
    for k, variant in enumerate(series):
        yy = ly + 46 + k * 42
        s += (f'<line x1="{lx}" y1="{yy}" x2="{lx+46}" y2="{yy}" stroke="{COLORS[variant]}" '
              f'stroke-width="4.5"/>\n')
        s += (f'<circle cx="{lx+23}" cy="{yy}" r="7" fill="#fff" stroke="{COLORS[variant]}" '
              f'stroke-width="4"/>\n')
        s += (f'<text x="{lx+60}" y="{yy+9}" font-family="{FONT}" font-size="{LEGEND}">'
              f'{esc(LABELS[variant])}</text>\n')
    return s + "</svg>\n"


def bar_chart(title: str, ylabel: str, categories: list[str],
              groups: list[tuple[str, list[float]]]) -> str:
    w, h = 1340, 780
    ml, mr, mt, mb = 155, 70, 56, 150
    pw, ph = w - ml - mr, h - mt - mb
    all_vals = [v for _, ys in groups for v in ys]
    lo, hi = 0.0, max(all_vals) * 1.16
    yticks = nice_ticks(lo, hi, 6)

    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}">\n<rect width="{w}" height="{h}" fill="#fff"/>\n')

    def ypos(v):
        return mt + ph * (1 - (v - lo) / (hi - lo))

    for t in yticks:
        y = ypos(t)
        s += f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#dcdcdc" stroke-width="1.5"/>\n'
        s += (f'<text x="{ml-14}" y="{y+9:.1f}" font-family="{FONT}" font-size="{TICK}" '
              f'text-anchor="end">{fmt(t)}</text>\n')
    s += f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#333" stroke-width="2.5"/>\n'
    s += f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#333" stroke-width="2.5"/>\n'

    ncat = len(categories)
    groupw = pw / ncat
    barw = groupw * 0.7 / len(groups)
    for ci, cat in enumerate(categories):
        x0 = ml + groupw * ci + groupw * 0.15
        for gi, (label, ys) in enumerate(groups):
            v = ys[ci]
            x = x0 + barw * gi
            y = ypos(v)
            s += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{barw-3:.1f}" '
                  f'height="{mt+ph-y:.1f}" fill="{COLORS.get(label, "#777")}"/>\n')
            s += (f'<text x="{x+barw/2:.1f}" y="{y-10:.1f}" font-family="{FONT}" '
                  f'font-size="{VALUE}" text-anchor="middle">{fmt(v)}</text>\n')
        s += (f'<text x="{ml+groupw*ci+groupw/2:.1f}" y="{mt+ph+44}" font-family="{FONT}" '
              f'font-size="{TICK}" text-anchor="middle">{esc(cat)}</text>\n')

    s += (f'<text x="40" y="{mt+ph/2}" font-family="{FONT}" font-size="{AXIS}" text-anchor="middle" '
          f'transform="rotate(-90 40 {mt+ph/2})">{esc(ylabel)}</text>\n')

    lx, ly = ml, h - 34
    for k, (label, _) in enumerate(groups):
        s += (f'<rect x="{lx + k*300}" y="{ly-24}" width="26" height="26" '
              f'fill="{COLORS.get(label, "#777")}"/>\n')
        s += (f'<text x="{lx + k*300 + 36}" y="{ly-3}" font-family="{FONT}" font-size="{LEGEND}">'
              f'{esc(LABELS.get(label, label))}</text>\n')
    return s + "</svg>\n"


def main() -> None:
    df = pd.read_csv(SUMMARY)
    os.makedirs(IMG, exist_ok=True)

    def series(scenario: str, col: str, durability="strict") -> dict[str, list]:
        res = {}
        for v in COLORS:
            ys = []
            for sc in SCALES:
                sub = df[(df.variant == v) & (df.scenario == scenario) &
                         (df.scale == sc) & (df.durability == durability)]
                ys.append(float(sub[col].iloc[0]) if len(sub) else None)
            res[v] = ys
        return res

    files = {}
    files["fig_size.svg"] = line_chart(
        "Размер базы данных", "МБ", series("size_mb", "value_median"), logy=True)
    files["fig_load.svg"] = line_chart(
        "Скорость массовой загрузки", "Заказов в секунду",
        series("bulk_load", "value_median"))
    files["fig_read.svg"] = line_chart(
        "Чтение заказа целиком", "Время, мс", series("order_full", "mean_median"))
    files["fig_agg.svg"] = line_chart(
        "Агрегация выручки", "Время, мс", series("aggregation_revenue", "mean_median"),
        logy=True)
    files["fig_create.svg"] = line_chart(
        "Создание заказа", "Время, мс", series("create_order", "mean_median"))

    scale = 100000
    groups = []
    for v in COLORS:
        ys = []
        for dur in ("strict", "relaxed"):
            sub = df[(df.variant == v) & (df.scenario == "create_order") &
                     (df.scale == scale) & (df.durability == dur)]
            ys.append(float(sub.mean_median.iloc[0]) if len(sub) else 0.0)
        groups.append((v, ys))
    files["fig_durability.svg"] = bar_chart(
        "Создание заказа: strict и relaxed (100 тыс. заказов)", "Время, мс",
        ["strict", "relaxed"], groups)

    for name, svg in files.items():
        with open(os.path.join(IMG, name), "w", encoding="utf-8") as f:
            f.write(svg)
        print("written", name)


if __name__ == "__main__":
    main()
