"""Рисунки по требованиям рецензии: Q-схема, блок-диаграмма GPSS,
блок-схема алгоритма по ГОСТ 19.701-90."""

import math
import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)

S = 2
REG = r"C:\Windows\Fonts\arial.ttf"
BOLD = r"C:\Windows\Fonts\arialbd.ttf"

INK = (30, 36, 44)
BLUE = (28, 56, 100)
FILL = (226, 236, 247)
ARROW = (28, 56, 100)


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, int(round(size * S)))


def P(v):
    return int(round(v * S))


def text(d, x, y, s, size=20, bold=False, fill=INK, anchor="mm"):
    d.text((P(x), P(y)), s, font=font(size, bold), fill=fill, anchor=anchor)


def rbox(d, x, y, w, h, fill=FILL, outline=BLUE, radius=10, width=3):
    d.rounded_rectangle([P(x), P(y), P(x + w), P(y + h)], radius=P(radius),
                        fill=fill, outline=outline, width=P(width))


def arrow(d, pts, color=ARROW, width=3, label=None, lsize=17, lpos=None):
    xs = [P(p[0]) for p in pts]
    ys = [P(p[1]) for p in pts]
    d.line(list(zip(xs, ys)), fill=color, width=P(width), joint="curve")
    # наконечник по последнему отрезку
    x1, y1 = pts[-2]
    x2, y2 = pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 12
    a1 = ang + math.radians(155)
    a2 = ang - math.radians(155)
    d.polygon([(P(x2), P(y2)),
               (P(x2 + L * math.cos(a1)), P(y2 + L * math.sin(a1))),
               (P(x2 + L * math.cos(a2)), P(y2 + L * math.sin(a2)))],
              fill=color)
    if label:
        if lpos is None:
            lpos = ((x1 + x2) / 2, (y1 + y2) / 2)
        text(d, lpos[0], lpos[1], label, size=lsize, fill=color)


# ---------------------------------------------------------------- Q-схема

def q_letter_box(d, x, y, w, h, letter, name=None, sub=None):
    rbox(d, x, y, w, h)
    text(d, x + w / 2, y + h * 0.42, letter, size=30, bold=True, fill=BLUE)
    if name:
        text(d, x + w / 2, y + h * 0.78, name, size=15, fill=BLUE)
    if sub:
        text(d, x + w / 2, y + h + 18, sub, size=15, fill=INK)


def q_source(d, cx, cy, r=30):
    d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)],
              fill=FILL, outline=BLUE, width=P(3))
    text(d, cx, cy, "И", size=30, bold=True, fill=BLUE)


def qscheme():
    img = Image.new("RGB", (P(1400), P(870)), "white")
    d = ImageDraw.Draw(img)

    # --- (а) edge-узел
    text(d, 30, 30, "(а) узел edge-сервера", size=22, bold=True, fill=BLUE, anchor="lm")
    q_source(d, 85, 165)
    text(d, 85, 120, "λe", size=18, fill=INK)
    text(d, 85, 210, "λ/3", size=17, fill=INK)
    q_letter_box(d, 190, 125, 150, 80, "Н", "QE1")
    q_letter_box(d, 420, 125, 190, 80, "К", "EDGE1", "μe = 800/с")
    arrow(d, [(116, 165), (188, 165)])
    arrow(d, [(342, 165), (418, 165)])
    arrow(d, [(612, 165), (670, 165)])
    text(d, 690, 165, "выход", size=17, fill=BLUE, anchor="lm")

    # --- (б) узел Origin
    text(d, 735, 30, "(б) узел Origin", size=22, bold=True, fill=BLUE, anchor="lm")
    q_source(d, 780, 165)
    text(d, 780, 118, "λo", size=18, fill=INK)
    text(d, 780, 212, "λ(1−P_hit)", size=16, fill=INK)
    q_letter_box(d, 865, 125, 130, 80, "Н", "QO")
    q_letter_box(d, 1030, 125, 200, 80, "К", "ORIGIN", "μo = 600/с")
    arrow(d, [(811, 165), (863, 165)])
    arrow(d, [(997, 165), (1028, 165)])
    arrow(d, [(1232, 165), (1280, 165)])
    text(d, 1286, 165, "выход", size=17, fill=BLUE, anchor="lm")

    # разделительная линия
    d.line([P(30), P(270), P(1370), P(270)], fill=(205, 212, 222), width=P(2))

    # --- (в) сеть
    text(d, 30, 300, "(в) Q-схема сети", size=22, bold=True, fill=BLUE, anchor="lm")
    q_source(d, 90, 520)
    text(d, 90, 470, "λ", size=18, fill=INK)
    text(d, 90, 566, "2000/с", size=16, fill=INK)

    rows = [(430, "QE1", "EDGE1"), (530, "QE2", "EDGE2"), (630, "QE3", "EDGE3")]
    # общая шина входа
    d.line([P(160), P(400), P(160), P(660)], fill=ARROW, width=P(3))
    arrow(d, [(122, 520), (159, 520)])
    for y, qn, kn in rows:
        q_letter_box(d, 220, y - 35, 130, 70, "Н", qn)
        q_letter_box(d, 400, y - 35, 150, 70, "К", kn)
        d.line([P(160), P(y), P(218), P(y)], fill=ARROW, width=P(3))
        arrow(d, [(352, y), (398, y)])
        # выход на шину
        d.line([P(550), P(y), P(600), P(y)], fill=ARROW, width=P(3))
    # шина выходов edge-узлов
    d.line([P(600), P(400), P(600), P(660)], fill=ARROW, width=P(3))
    # попадания
    arrow(d, [(600, 520), (1116, 520)], label="P_hit", lpos=(760, 496))
    # промахи вниз к QO
    arrow(d, [(600, 660), (600, 720), (650, 720)], label="1 − P_hit", lpos=(620, 690))
    q_letter_box(d, 656, 685, 140, 70, "Н", "QO")
    q_letter_box(d, 850, 685, 170, 70, "К", "ORIGIN", "μo = 600/с")
    arrow(d, [(798, 720), (848, 720)])
    arrow(d, [(1022, 720), (1110, 720)])

    # общий выход
    rbox(d, 1120, 450, 130, 340, fill=(240, 245, 250), outline=BLUE, radius=14)
    text(d, 1185, 620, "Выход", size=22, bold=True, fill=BLUE)

    text(d, 30, 830,
         "P_hit — доля попаданий в кэш, 1 − P_hit — доля промахов; "
         "t_net = 10 мс — время передачи edge ↔ Origin в одну сторону",
         size=17, fill=INK, anchor="lm")

    img = img.resize((1400, 870), Image.LANCZOS)
    path = os.path.join(FIG, "fig_qscheme.png")
    img.save(path, dpi=(220, 220))
    return path


# ---------------------------------------------------------------- блок-диаграмма GPSS

def gblock(d, x, y, name, operand, w=240, h=56):
    rbox(d, x, y, w, h, fill=(241, 245, 251), outline=BLUE, radius=8, width=2)
    text(d, x + w / 2, y + h * 0.36, name, size=19, bold=True, fill=BLUE)
    text(d, x + w / 2, y + h * 0.72, operand, size=14, fill=INK)


def gpss_blocks():
    W, H = 1340, 1140
    img = Image.new("RGB", (P(W), P(H)), "white")
    d = ImageDraw.Draw(img)

    col = {"E1": 90, "E2": 400, "E3": 710, "LM": 1010}
    bw = 230

    # входная часть
    gblock(d, 440, 20, "GENERATE", "(Exp(2,0,0.5)),,,100000")
    gblock(d, 440, 112, "TRANSFER", ".6667,E1,E23")
    gblock(d, 440, 204, "E23 TRANSFER", ".5,E2,E3")

    arrow(d, [(555, 78), (555, 110)], label="0,6667", lpos=(600, 95))
    arrow(d, [(438, 140), (200, 140), (200, 294)], label="0,3333", lpos=(300, 128))

    # ветви edge
    names = ["QUEUE", "SEIZE", "DEPART", "ADVANCE", "RELEASE", "TRANSFER",
             "TABULATE", "TERMINATE"]
    ops = {
        "E1": ["QE1", "EDGE1", "QE1", "(Exp(3,0,1.25))", "EDGE1", ".2,,LMISS", "RT", "1"],
        "E2": ["QE2", "EDGE2", "QE2", "(Exp(4,0,1.25))", "EDGE2", ".2,,LMISS", "RT", "1"],
        "E3": ["QE3", "EDGE3", "QE3", "(Exp(5,0,1.25))", "EDGE3", ".2,,LMISS", "RT", "1"],
    }
    start_y = 296
    step = 92
    for key in ("E1", "E2", "E3"):
        x = col[key]
        for i, nm in enumerate(names):
            y = start_y + i * step
            gblock(d, x, y, nm, ops[key][i], w=bw)
            if i < len(names) - 1:
                nx = 0.8 if i == 5 else 1.0  # TRANSFER -> hit 0,8
                tp = x + bw / 2
                arrow(d, [(tp, y + 56), (tp, y + step - 2)],
                      label=("0,8" if i == 5 else None),
                      lpos=(tp + 22, y + 74), lsize=15)
        # промах: от TRANSFER .2 к шине LMISS
        y_tr = start_y + 5 * step
        cx = x + bw
        busx = {"E1": 360, "E2": 670, "E3": 980}[key]
        arrow(d, [(cx, y_tr + 28), (busx, y_tr + 28)])
        d.line([P(busx), P(y_tr + 28), P(busx), P(1100)],
               fill=ARROW, width=P(3))
        text(d, busx - 8, y_tr + 20, "0,2", size=15, fill=ARROW, anchor="rm")

    # E23 -> ветви E2 и E3
    arrow(d, [(555, 260), (555, 294)], label="0,5", lpos=(590, 278))
    arrow(d, [(670, 232), (840, 232), (840, 294)], label="0,5", lpos=(760, 218))

    # шина промахов -> LMISS
    d.line([P(360), P(1100), P(995), P(1100)], fill=ARROW, width=P(3))
    arrow(d, [(995, 1100), (995, 330), (1008, 330)], label="0,2", lpos=(1040, 278))

    # ветвь LMISS
    lm = ["ADVANCE", "QUEUE", "SEIZE", "DEPART", "ADVANCE", "RELEASE",
          "ADVANCE", "TABULATE", "TERMINATE"]
    lm_ops = ["10", "QO", "ORIGIN", "QO", "(Exp(6,0,1.6667))", "ORIGIN",
              "10", "RT", "1"]
    y0 = 296
    for i, (nm, op) in enumerate(zip(lm, lm_ops)):
        y = y0 + i * step
        gblock(d, col["LM"], y, nm, op, w=bw)
        if i < len(lm) - 1:
            arrow(d, [(col["LM"] + bw / 2, y + 56),
                      (col["LM"] + bw / 2, y + step - 2)])

    text(d, 30, 1122,
         "LMISS — метка ветви промаха; ветви EDGE1…EDGE3 построены одинаково; "
         "на стрелках — вероятности перехода TRANSFER",
         size=16, fill=INK, anchor="lm")

    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(FIG, "fig_gpss_blocks.png")
    img.save(path, dpi=(220, 220))
    return path


# ---------------------------------------------------------------- ГОСТ 19.701-90

def terminator(d, cx, y, w, h, label):
    rbox(d, cx - w / 2, y, w, h, fill=(245, 248, 252), outline=(30, 30, 30),
         radius=h / 2, width=3)
    text(d, cx, y + h / 2, label, size=20)


def process(d, cx, y, w, h, lines):
    d.rectangle([P(cx - w / 2), P(y), P(cx + w / 2), P(y + h)],
                fill=(245, 248, 252), outline=(30, 30, 30), width=P(3))
    if isinstance(lines, str):
        lines = [lines]
    n = len(lines)
    for i, ln in enumerate(lines):
        text(d, cx, y + h * (i + 0.5) / n, ln, size=18)


def decision(d, cx, y, w, h, lines):
    pts = [(cx, y), (cx + w / 2, y + h / 2), (cx, y + h), (cx - w / 2, y + h / 2)]
    d.polygon([(P(a), P(b)) for a, b in pts], fill=(245, 248, 252),
              outline=(30, 30, 30), width=P(3))
    if isinstance(lines, str):
        lines = [lines]
    n = len(lines)
    for i, ln in enumerate(lines):
        text(d, cx, y + h / 2 + (i - (n - 1) / 2) * 22, ln, size=18)


def io_block(d, cx, y, w, h, lines):
    sk = 22
    pts = [(cx - w / 2 + sk, y), (cx + w / 2, y), (cx + w / 2 - sk, y + h),
           (cx - w / 2, y + h)]
    d.polygon([(P(a), P(b)) for a, b in pts], fill=(245, 248, 252),
              outline=(30, 30, 30), width=P(3))
    if isinstance(lines, str):
        lines = [lines]
    n = len(lines)
    for i, ln in enumerate(lines):
        text(d, cx, y + h * (i + 0.5) / n, ln, size=18)


def document(d, cx, y, w, h, lines):
    x0, x1 = cx - w / 2, cx + w / 2
    amp = 9
    pts = [(x0, y), (x1, y)]
    for k in range(1, 61):
        xx = x1 - (x1 - x0) * k / 60
        yy = y + h + amp * math.sin(2 * math.pi * 1.5 * k / 60)
        pts.append((xx, yy))
    d.polygon([(P(a), P(b)) for a, b in pts], fill=(245, 248, 252),
              outline=(30, 30, 30), width=P(3))
    if isinstance(lines, str):
        lines = [lines]
    n = len(lines)
    for i, ln in enumerate(lines):
        text(d, cx, y + (h - 8) * (i + 0.5) / n, ln, size=18)


def flowchart():
    W, H = 1000, 1370
    img = Image.new("RGB", (P(W), P(H)), "white")
    d = ImageDraw.Draw(img)

    C = 500
    terminator(d, C, 20, 220, 52, "Начало")
    io_block(d, C, 112, 560, 62, ["Ввод параметров: λ, μe, μo,", "t_net, P_hit, N"])
    process(d, C, 214, 560, 60, ["Инициализация GPSS-модели", "N = 100 000 запросов"])
    process(d, C, 314, 560, 60, "Генерация запроса (интервал Exp 0,5 мс)")
    process(d, C, 414, 560, 60, "Выбор edge-сервера (равновероятно)")
    process(d, C, 514, 560, 60, ["Очередь QE, обслуживание на edge", "(Exp 1,25 мс)"])
    decision(d, C, 614, 320, 100, "Попадание в кэш?")
    process(d, C, 770, 600, 92,
            ["Передача на Origin (10 мс), очередь QO,", "обслуживание Origin (Exp 1,67 мс),",
             "возврат на edge (10 мс)"])
    process(d, C, 900, 460, 60, ["TABULATE RT — фиксация", "времени отклика"])
    decision(d, C, 985, 400, 110, ["Обработано", "N запросов?"])
    document(d, C, 1150, 600, 74,
             ["Отчёт GPSS World:", "FACILITIES, QUEUES, TABLES, гистограммы"])
    terminator(d, C, 1275, 220, 52, "Конец")

    # вертикальные связи
    arrow(d, [(C, 72), (C, 110)])
    arrow(d, [(C, 174), (C, 212)])
    arrow(d, [(C, 274), (C, 312)])
    arrow(d, [(C, 374), (C, 412)])
    arrow(d, [(C, 474), (C, 512)])
    arrow(d, [(C, 574), (C, 612)])
    arrow(d, [(C, 714), (C, 768)], label="Нет", lpos=(C + 26, 740))
    arrow(d, [(C, 862), (C, 898)])

    # «да» в обход Origin
    arrow(d, [(340, 664), (150, 664), (150, 930), (268, 930)],
          label="Да", lpos=(300, 640))

    arrow(d, [(C, 960), (C, 983)])
    arrow(d, [(C, 1095), (C, 1148)], label="Да", lpos=(C + 26, 1120))
    arrow(d, [(C, 1224), (C, 1273)])

    # цикл «нет»
    arrow(d, [(300, 1040), (62, 1040), (62, 344), (218, 344)],
          label="Нет", lpos=(250, 1018))

    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(FIG, "fig_flowchart.png")
    img.save(path, dpi=(220, 220))
    return path


def main():
    print(qscheme())
    print(gpss_blocks())
    print(flowchart())


if __name__ == "__main__":
    main()
