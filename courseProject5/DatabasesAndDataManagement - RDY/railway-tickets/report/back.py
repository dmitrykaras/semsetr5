"""Заключение, список литературы и приложения."""
from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

import data
from helpers import Ctx, _set_run_font, listing, para

REFERENCES = [
    "Oracle Java Documentation [Электронный ресурс]. — URL: https://docs.oracle.com/en/java/ "
    "(дата обращения: 10.11.2026).",
    "Spring Boot Reference Documentation [Электронный ресурс]. — URL: "
    "https://docs.spring.io/spring-boot/ (дата обращения: 10.11.2026).",
    "PostgreSQL 16 Documentation [Электронный ресурс]. — URL: "
    "https://www.postgresql.org/docs/16/ (дата обращения: 10.11.2026).",
    "PostgreSQL 16 Documentation. Performance Tips [Электронный ресурс]. — URL: "
    "https://www.postgresql.org/docs/16/performance-tips.html (дата обращения: 10.11.2026).",
    "MongoDB Manual. Version 7.0 [Электронный ресурс]. — URL: "
    "https://www.mongodb.com/docs/manual/ (дата обращения: 10.11.2026).",
    "WiredTiger Storage Engine [Электронный ресурс]. — URL: https://source.wiredtiger.com/ "
    "(дата обращения: 10.11.2026).",
    "Docker Documentation [Электронный ресурс]. — URL: https://docs.docker.com/ "
    "(дата обращения: 10.11.2026).",
    "Дейт К. Дж. Введение в системы баз данных. — 8-е изд. — М.: Вильямс, 2005. — 1328 с.",
    "Кузнецов С. Д. Базы данных: учебник. — М.: Академия, 2012. — 496 с.",
    "Хомоненко А. Д., Цыганков В. М., Мальцев М. Г. Базы данных: учебник для вузов. — "
    "6-е изд. — СПб.: Корона-Век, 2009. — 736 с.",
    "Клеппман М. Высоконагруженные приложения. Программирование, масштабирование, "
    "поддержка. — СПб.: Питер, 2018. — 640 с.",
    "Bradshaw S., Brazil E., Chodorow K. MongoDB: The Definitive Guide. — 3rd ed. — "
    "Sebastopol: O'Reilly Media, 2019. — 514 p.",
]

BENCH_MAIN = """if (suite) {
    int repeats = Integer.parseInt(a.getOrDefault("repeats", "3"));
    List<String> durabilities =
        Arrays.asList(a.getOrDefault("durabilities", "strict,relaxed").split(","));
    for (int r = 1; r <= repeats; r++) {
        // порядок СУБД чередуется, чтобы не было систематического смещения
        List<String> order = (r % 2 == 1)
                ? List.of("postgres", "mongo") : List.of("mongo", "postgres");
        for (String durability : durabilities) {
            for (String db : order) {
                startOnly(db);              // docker compose stop/up + пауза 30 с
                runOne(db, scales, durability, "r" + r, cfg);
            }
        }
    }
}"""

MONGO_STORE = """public void reset() {
    db.drop();
    col("passengers").createIndex(Indexes.ascending("passportNumber"),
                                  new IndexOptions().unique(true));
    col("passenger_cards").createIndex(Indexes.ascending("cardNumber"),
                                       new IndexOptions().unique(true));
    col("passenger_cards").createIndex(Indexes.ascending("passengerId"));
    col("orders").createIndex(Indexes.ascending("orderNumber"),
                              new IndexOptions().unique(true));
    col("orders").createIndex(Indexes.ascending("cardId"));
    col("tickets").createIndex(Indexes.ascending("ticketNumber"),
                               new IndexOptions().unique(true));
    col("tickets").createIndex(Indexes.ascending("orderId"));
}

public void insertOrders(List<Order> list) {
    if (embedded) {
        List<Document> docs = new ArrayList<>(list.size());
        for (Order o : list) {
            List<Document> tickets = new ArrayList<>();
            for (Ticket t : o.tickets()) tickets.add(ticketDoc(t, true));
            docs.add(new Document("_id", o.id())
                    .append("orderNumber", o.orderNumber())
                    .append("card", cardSnapshot(o.card()))
                    .append("tickets", tickets));
        }
        col("orders_embedded").insertMany(docs, UNORDERED);
    } else {
        List<Document> orderDocs = new ArrayList<>(list.size());
        List<Document> ticketDocs = new ArrayList<>(list.size() * 3);
        for (Order o : list) {
            orderDocs.add(new Document("_id", o.id())
                    .append("orderNumber", o.orderNumber())
                    .append("cardId", o.card().id()));
            for (Ticket t : o.tickets()) ticketDocs.add(ticketDoc(t, false));
        }
        // без replica set многодокументных транзакций в MongoDB нет
        col("orders").insertMany(orderDocs, UNORDERED);
        col("tickets").insertMany(ticketDocs, UNORDERED);
    }
}"""


def _appendix_title(ctx: Ctx, text: str) -> None:
    p = ctx.doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    _set_run_font(p.add_run(text), size=14, bold=True)


def build(ctx: Ctx) -> None:
    pg_a = data.med("pg_joined", 1_000_000, "aggregation_revenue")
    a_a = data.med("mongo_A_referenced", 1_000_000, "aggregation_revenue")
    b_a = data.med("mongo_B_embedded", 1_000_000, "aggregation_revenue")
    pg_c = data.med("pg_joined", 1_000_000, "create_order")
    a_c = data.med("mongo_A_referenced", 1_000_000, "create_order")
    b_c = data.med("mongo_B_embedded", 1_000_000, "create_order")

    ctx.heading(1, "ЗАКЛЮЧЕНИЕ")

    para(ctx, "В работе получилась система продажи железнодорожных билетов, "
              "данные которой можно хранить в PostgreSQL или в MongoDB, причём "
              "MongoDB — в двух вариантах. Для всех трёх схем написан общий "
              "генератор, поэтому базы получали одинаковые данные, и это "
              "подтверждено контрольными суммами.")

    para(ctx, "Сравнение показало, что универсального ответа нет. На миллионе "
              f"заказов агрегация выручки заняла {data.fmt(pg_a, 0)} мс в "
              f"PostgreSQL, {data.fmt(b_a, 0)} мс в схеме B и {data.fmt(a_a, 0)} мс "
              f"в схеме A. Разрыв между PostgreSQL и ссылочной схемой — "
              f"{data.fmt(a_a / pg_a, 0)} раз. Причина в $lookup: схема A соединяет "
              "коллекции для каждого заказа, а PostgreSQL делает это пакетно. Схема "
              "B, где заказ лежит одним документом, отстаёт от PostgreSQL всего в "
              f"{data.fmt(b_a / pg_a, 1)} раза.")

    para(ctx, "В чтении заказа порядок обратный: PostgreSQL, схема B, схема A. "
              "Здесь снова выигрывает вложенность — заказ читается без соединений. "
              "А вот по размеру и загрузке MongoDB заметно впереди: на миллионе "
              "заказов PostgreSQL занимает 849 МБ против 364 МБ у схемы A и 237 МБ "
              "у схемы B, а загружает 7,7 тыс. заказов в секунду против 10,5 и "
              "18 тыс. Сжатие WiredTiger и меньшее число таблиц дают ощутимый "
              "выигрыш.")

    para(ctx, "Создание заказа быстрее всего в схеме B — "
              f"{data.fmt(b_c, 2)} мс. Схема A тратит {data.fmt(a_c, 2)} мс: она "
              "вставляет заказ и билеты двумя операциями и без транзакции. "
              f"PostgreSQL занимает {data.fmt(pg_c, 2)} мс, потому что делает всё в "
              "одной транзакции и проверяет внешние ключи. Обновление билета у всех "
              "примерно одинаковое (3,5–5 мс): здесь время уходит на фиксацию на "
              "диске, а не на работу с данными.")

    para(ctx, "Если выбирать базу под такую систему, то для транзакций и отчётов "
              "логичнее PostgreSQL: он даёт целостность и кратно быстрее считает "
              "выручку. Если преобладает чтение готовых заказов и допустимо "
              "дублировать карту в заказе, подойдёт вложенная схема MongoDB: она "
              "быстрее читает и создаёт заказы и занимает меньше места. Ссылочная "
              "схема MongoDB в этой предметной области проигрывает: она быстрее "
              "PostgreSQL только по загрузке, а в остальном уступает обоим "
              "вариантам.")

    para(ctx, "Ограничения работы — одна машина, контейнеры с двумя процессорами, "
              "одиночный узел MongoDB без транзакций и без репликации. Кроме того, "
              "схема B в сценарии tickets_by_train возвращает заказы, а не билеты. "
              "Дальше имеет смысл проверить replica set и шардирование, добавить "
              "смешанную нагрузку и посмотреть на поведение баз при одновременных "
              "покупках и отменах.")

    # ---------------- литература ----------------
    ctx.heading(1, "СПИСОК ЛИТЕРАТУРЫ")
    for i, ref in enumerate(REFERENCES, 1):
        p = ctx.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(0)
        _set_run_font(p.add_run(f"{i}. {ref}"), size=13)

    # ---------------- приложения ----------------
    ctx.heading(1, "ПРИЛОЖЕНИЯ")
    para(ctx, "Ниже приведены два фрагмента кода: цикл серийного запуска и "
              "основные операции слоя доступа к MongoDB. Остальной код проекта "
              "лежит в каталоге railway-tickets.")

    _appendix_title(ctx, "ПРИЛОЖЕНИЕ А. Серийный режим запуска")
    listing(ctx, "Фрагмент класса BenchMain", BENCH_MAIN)

    _appendix_title(ctx, "ПРИЛОЖЕНИЕ Б. Работа с MongoDB")
    listing(ctx, "Фрагмент класса MongoStore", MONGO_STORE)
