"""Схемы для отчёта: ER-модель, две документные схемы, архитектура приложения.

Размеры подобраны так, чтобы при вставке в документ шириной 16 см подписи
внутри схем читались шрифтом примерно 9-10 пт.
"""
from __future__ import annotations

import os

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
FONT = "Times New Roman"

TITLE = 32
ENT = 27
ROW = 23
NOTE = 21

HEADER = ('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
          'viewBox="0 0 {w} {h}">\n'
          '<defs><marker id="arr" markerWidth="9" markerHeight="9" refX="8" refY="4.5" '
          'orient="auto" markerUnits="strokeWidth">'
          '<path d="M0,0 L9,4.5 L0,9 z" fill="#333"/></marker></defs>\n'
          '<rect width="{w}" height="{h}" fill="#ffffff"/>\n')


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=ROW, anchor="start", bold=False, fill="#111", italic=False):
    weight = ' font-weight="bold"' if bold else ""
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'text-anchor="{anchor}" fill="{fill}"{weight}{style}>{esc(s)}</text>\n')


def rect(x, y, w, h, fill="#ffffff", stroke="#333", width=2.5, rx=8):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>\n')


def line(x1, y1, x2, y2, color="#333", width=2.5, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" marker-end="url(#arr)"{d}/>\n')


def entity(x, y, w, title, rows, fill="#eef3fa", title_fill="#d8e4f3"):
    h = 50 + 30 * len(rows) + 10
    out = rect(x, y, w, h, fill=fill)
    out += rect(x, y, w, 50, fill=title_fill, stroke="#333", width=2.5)
    out += text(x + w / 2, y + 34, title, ENT, "middle", True)
    for i, row in enumerate(rows):
        out += text(x + 14, y + 50 + 30 * i + 22, row, ROW)
    return out, h


def note(x, y, w, lines, fill="#fff8e1"):
    h = 24 + 28 * len(lines)
    out = rect(x, y, w, h, fill=fill, rx=6, width=2)
    for i, s in enumerate(lines):
        out += text(x + 14, y + 32 + 28 * i, s, NOTE, italic=True)
    return out, h


def diagram_er() -> str:
    w, h = 1290, 990
    s = HEADER.format(w=w, h=h)
    s += text(w / 2, 44, "Реляционная модель (PostgreSQL, стратегия JOINED)", TITLE, "middle", True)

    s += entity(30, 90, 340, "passengers", [
        "id  BIGINT  PK", "full_name  VARCHAR", "passport_number  UQ"])[0]
    s += entity(30, 330, 380, "passenger_cards", [
        "id  BIGINT  PK", "card_number  UQ", "passenger_id  FK"])[0]
    s += entity(500, 330, 330, "orders", [
        "id  BIGINT  PK", "order_number  UQ", "card_id  FK"])[0]
    s += entity(500, 590, 370, "tickets", [
        "id  BIGINT  PK", "ticket_number  UQ", "price  FLOAT", "order_id  FK"])[0]

    s += entity(30, 810, 390, "long_distance_tickets", [
        "id  PK, FK -> tickets", "train_number", "car_number, seat_number"])[0]
    s += entity(470, 810, 360, "suburban_tickets", [
        "id  PK, FK -> tickets", "zone, valid_days"])[0]
    s += entity(880, 810, 370, "baggage_tickets", [
        "id  PK, FK -> tickets", "weight_kg"])[0]

    s += line(200, 248, 200, 330)
    s += text(210, 292, "1 : N", NOTE)
    s += line(410, 400, 500, 400)
    s += text(425, 388, "1 : N", NOTE)
    s += line(665, 488, 665, 590)
    s += text(675, 545, "1 : N", NOTE)
    s += line(600, 766, 230, 810)
    s += text(360, 780, "1 : 1", NOTE)
    s += line(690, 766, 650, 810)
    s += text(700, 790, "1 : 1", NOTE)
    s += line(820, 766, 1060, 810)
    s += text(900, 780, "1 : 1", NOTE)
    return s + "</svg>\n"


def diagram_mongo_a() -> str:
    w, h = 1170, 800
    s = HEADER.format(w=w, h=h)
    s += text(w / 2, 44, "Схема A: ссылочная модель MongoDB", TITLE, "middle", True)

    s += entity(30, 80, 330, "passengers", [
        "_id: Long", "fullName: String", "passportNumber: UQ"],
        fill="#fdeeee", title_fill="#f6dcdc")[0]
    s += entity(30, 300, 390, "passenger_cards", [
        "_id: Long", "cardNumber: UQ", "passengerId: Long", "discountPercent: Double"],
        fill="#fdeeee", title_fill="#f6dcdc")[0]
    s += entity(520, 300, 330, "orders", [
        "_id: Long", "orderNumber: UQ", "cardId: Long"],
        fill="#fdeeee", title_fill="#f6dcdc")[0]

    out = rect(430, 570, 700, 190, fill="#fdeeee")
    out += rect(430, 570, 700, 50, fill="#f6dcdc", stroke="#333")
    out += text(780, 604, "tickets  (type: long | suburban | baggage)", ENT, "middle", True)
    out += text(448, 650, "общие: _id, ticketNumber (UQ), price, type, orderId", ROW)
    out += text(448, 682, "long: trainNumber, carNumber, seatNumber", ROW)
    out += text(448, 714, "suburban: zone, validDays;   baggage: weightKg", ROW)
    s += out

    s += line(195, 260, 195, 300)
    s += text(205, 286, "1 : N", NOTE)
    s += line(420, 400, 520, 380)
    s += text(440, 378, "1 : N", NOTE)
    s += line(685, 466, 685, 570)
    s += text(695, 520, "1 : N", NOTE)

    s += note(30, 570, 360, [
        "Связи — по идентификаторам,",
        "как в реляционной модели.",
        "Чтение заказа требует",
        "$lookup по cardId и orderId."])[0]
    return s + "</svg>\n"


def diagram_mongo_b() -> str:
    w, h = 1170, 790
    s = HEADER.format(w=w, h=h)
    s += text(w / 2, 44, "Схема B: вложенная модель MongoDB", TITLE, "middle", True)

    s += rect(30, 80, 760, 690, fill="#eaf4ea")
    s += text(410, 122, "orders_embedded — один документ на заказ", ENT, "middle", True)
    s += text(55, 165, "_id: Long,  orderNumber: String (UQ)", ROW)

    s += rect(60, 190, 700, 150, fill="#ffffff")
    s += text(80, 226, "card: { вложенный документ }", 25, bold=True)
    s += text(80, 262, "cardId, cardNumber, category,", ROW)
    s += text(80, 294, "discountPercent — снимок карты", ROW)

    s += rect(60, 370, 700, 370, fill="#ffffff")
    s += text(80, 406, "tickets: [ массив документов ]", 25, bold=True)
    s += text(80, 442, "общие: id, ticketNumber, price, type", ROW)
    s += text(80, 476, "long: trainNumber, carNumber, seatNumber", ROW)
    s += text(80, 510, "suburban: zone, validDays", ROW)
    s += text(80, 544, "baggage: weightKg", ROW)
    s += text(80, 594, "Индексы: orderNumber (UQ), card.cardId,", ROW, italic=True)
    s += text(80, 626, "tickets.trainNumber", ROW, italic=True)
    s += text(80, 676, "Весь заказ читается одним запросом:", ROW)
    s += text(80, 708, "соединений и $lookup нет.", ROW)

    s += note(820, 160, 320, [
        "Плюсы:", "• чтение одним запросом", "• меньше обращений к БД",
        "• компактнее на диске", "Минусы:", "• дублирование карты",
        "• аномалии при изменении"])[0]
    return s + "</svg>\n"


def diagram_arch() -> str:
    w, h = 1150, 860
    s = HEADER.format(w=w, h=h)
    s += text(w / 2, 44, "Архитектура приложения", TITLE, "middle", True)

    def layer(x, y, ww, hh, title, sub="", fill="#eef3fa", size=27):
        out = rect(x, y, ww, hh, fill=fill)
        out += text(x + ww / 2, y + hh / 2 + (0 if not sub else -8), title, size, "middle", True)
        if sub:
            out += text(x + ww / 2, y + hh / 2 + 26, sub, 21, "middle")
        return out

    s += layer(370, 80, 410, 80, "Браузер", "Thymeleaf-страницы", "#ffffff")
    s += line(575, 160, 575, 215)
    s += layer(310, 215, 530, 80, "Контроллеры", "@Controller, HTTP-запросы")
    s += line(575, 295, 575, 350)
    s += layer(310, 350, 530, 80, "Сервисы", "@Service, @Transactional")
    s += line(575, 430, 575, 485)

    s += rect(60, 485, 1030, 300, fill="#f7f7f7")
    s += text(575, 520, "Слой доступа к данным", ENT, "middle", True)

    s += layer(95, 545, 440, 95, "Spring Data JPA", "JpaRepository, Hibernate", "#eef3fa", 25)
    s += layer(615, 545, 440, 95, "Spring Data MongoDB", "MongoRepository, @Document", "#eaf4ea", 25)
    s += line(315, 640, 315, 690)
    s += line(835, 640, 835, 690)
    s += layer(95, 690, 440, 75, "JDBC", "postgresql-42.x", "#ffffff", 25)
    s += layer(615, 690, 440, 75, "Mongo Java Driver", "mongodb-driver-sync", "#ffffff", 25)
    s += line(315, 765, 315, 805)
    s += line(835, 765, 835, 805)
    s += layer(120, 805, 390, 50, "PostgreSQL 16", "", "#d8e4f3", 24)
    s += layer(640, 805, 390, 50, "MongoDB 7", "", "#cfe6cf", 24)

    s += note(865, 70, 250, [
        "BenchMain —", "отдельно от", "веб-приложения,",
        "через JDBC и", "Mongo Driver"])[0]
    return s + "</svg>\n"


def main() -> None:
    os.makedirs(IMG, exist_ok=True)
    files = {
        "fig_er.svg": diagram_er(),
        "fig_mongo_a.svg": diagram_mongo_a(),
        "fig_mongo_b.svg": diagram_mongo_b(),
        "fig_arch.svg": diagram_arch(),
    }
    for name, svg in files.items():
        with open(os.path.join(IMG, name), "w", encoding="utf-8") as f:
            f.write(svg)
        print("written", name)


if __name__ == "__main__":
    main()
