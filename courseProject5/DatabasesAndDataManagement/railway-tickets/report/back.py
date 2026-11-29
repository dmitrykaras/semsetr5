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
    "Obe R., Hsu L. PostgreSQL: Up and Running. — 3rd ed. — Sebastopol: O'Reilly Media, "
    "2017. — 314 p.",
    "Bradshaw S., Brazil E., Chodorow K. MongoDB: The Definitive Guide. — 3rd ed. — "
    "Sebastopol: O'Reilly Media, 2019. — 514 p.",
    "ГОСТ 7.32-2017. Система стандартов по информации, библиотечному и издательскому делу. "
    "Отчёт о научно-исследовательской работе. Структура и правила оформления. — М.: "
    "Стандартинформ, 2017. — 27 с.",
    "ГОСТ Р 7.0.5-2008. Библиографическая ссылка. Общие требования и правила составления. — "
    "М.: Стандартинформ, 2008. — 23 с.",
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
    col("tickets").createIndex(Indexes.ascending("trainNumber"),
                               new IndexOptions().sparse(true));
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

POSTGRES_STORE = """private static final String[] DDL = {
    "DROP SCHEMA IF EXISTS bench CASCADE",
    "CREATE SCHEMA bench",
    "CREATE TABLE bench.passengers ("
        + "id BIGINT PRIMARY KEY, "
        + "full_name VARCHAR(255) NOT NULL, "
        + "birth_date DATE NOT NULL, "
        + "passport_number VARCHAR(32) NOT NULL UNIQUE)",
    "CREATE TABLE bench.passenger_cards ("
        + "id BIGINT PRIMARY KEY, "
        + "card_number VARCHAR(32) NOT NULL UNIQUE, "
        + "category VARCHAR(32) NOT NULL, "
        + "discount_percent DOUBLE PRECISION NOT NULL, "
        + "issue_date DATE NOT NULL, "
        + "passenger_id BIGINT NOT NULL "
        + "REFERENCES bench.passengers(id))",
    "CREATE TABLE bench.orders ("
        + "id BIGINT PRIMARY KEY, "
        + "order_number VARCHAR(32) NOT NULL UNIQUE, "
        + "card_id BIGINT NOT NULL "
        + "REFERENCES bench.passenger_cards(id))",
    "CREATE TABLE bench.tickets ("
        + "id BIGINT PRIMARY KEY, "
        + "ticket_number INTEGER NOT NULL UNIQUE, "
        + "price DOUBLE PRECISION NOT NULL, "
        + "order_id BIGINT REFERENCES bench.orders(id))",
    "CREATE TABLE bench.long_distance_tickets ("
        + "id BIGINT PRIMARY KEY REFERENCES bench.tickets(id), "
        + "train_number VARCHAR(16) NOT NULL, "
        + "car_number INTEGER NOT NULL, "
        + "seat_number INTEGER NOT NULL)",
    ...
};"""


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
    pg_r = data.med("pg_joined", 1_000_000, "order_full")
    a_r = data.med("mongo_A_referenced", 1_000_000, "order_full")
    b_r = data.med("mongo_B_embedded", 1_000_000, "order_full")
    pg_c = data.med("pg_joined", 1_000_000, "create_order")
    a_c = data.med("mongo_A_referenced", 1_000_000, "create_order")
    b_c = data.med("mongo_B_embedded", 1_000_000, "create_order")

    ctx.heading(1, "ЗАКЛЮЧЕНИЕ")

    para(ctx, "В работе спроектирована и реализована система продажи железнодорожных "
              "билетов, данные которой могут храниться в PostgreSQL или в MongoDB — "
              "в двух вариантах документной модели. Для трёх вариантов хранения "
              "разработан общий детерминированный генератор данных, написаны сценарии "
              "бенчмарка и проведена серия замеров с повторами на масштабах от 1 тыс. "
              "до 1 млн заказов. Это позволило сравнить СУБД не по отдельным "
              "показателям, а по совокупности характеристик: скорости чтения и записи, "
              "пропускной способности загрузки, размеру на диске и целостности данных.")

    para(ctx, "Главный результат работы состоит в том, что выбор СУБД для данной "
              "предметной области не является однозначным и зависит от преобладающего "
              "типа нагрузки. На миллионе заказов агрегация выручки заняла "
              f"{data.fmt(pg_a, 0)} мс в PostgreSQL, {data.fmt(b_a, 0)} мс в схеме B "
              f"и {data.fmt(a_a, 0)} мс в схеме A. Разрыв между PostgreSQL и ссылочной "
              f"схемой MongoDB составил {data.fmt(a_a / pg_a, 0)} раз: причина в том, "
              "что запрос со стороны заказов требует двух соединений $lookup, а "
              "реляционная СУБД выполняет соединение таблиц по индексам и умеет "
              "агрегировать строки потоково. Схема B, где заказ хранится одним "
              "документом, приближается к PostgreSQL по времени агрегации.")

    para(ctx, "При чтении заказа целиком картина обратная: "
              f"{data.fmt(pg_r, 2)} мс в PostgreSQL, {data.fmt(b_r, 2)} мс в схеме B "
              f"и {data.fmt(a_r, 2)} мс в схеме A. Схема B выигрывает у схемы A, "
              "потому что весь заказ лежит в одном документе и читается без "
              "соединений; ссылочная схема вынуждена выполнять два $lookup. "
              "Преимущество PostgreSQL на этой операции объясняется тем, что заказ "
              "с билетами читается одним запросом по первичному ключу с соединением "
              "по индексам, а накладные расходы на разбор BSON и построение "
              "документа у MongoDB выше.")

    para(ctx, "Создание заказа быстрее всего выполняется в схеме B — "
              f"{data.fmt(b_c, 2)} мс против {data.fmt(a_c, 2)} мс в схеме A и "
              f"{data.fmt(pg_c, 2)} мс в PostgreSQL. Схема A выполняет две отдельные "
              "вставки (заказ и билеты), причём без транзакции, поэтому проигрывает "
              "и схеме B, и реляционной СУБД, которая вставляет заказ и билеты в "
              "одной транзакции. Массовая загрузка, наоборот, быстрее у MongoDB: "
              "отсутствие проверки внешних ключей и меньшее число таблиц снижают "
              "стоимость вставки.")

    para(ctx, "По размеру на диске MongoDB выигрывает заметно: данные сжимаются "
              "движком WiredTiger, тогда как PostgreSQL хранит строки без сжатия "
              "(кроме TOAST для длинных значений). Вложенная схема B дополнительно "
              "компактнее ссылочной, потому что не хранит отдельные коллекции "
              "заказов и билетов и не дублирует служебные поля.")

    para(ctx, "Практическая рекомендация по итогам работы выглядит так. Для системы, "
              "в которой важны транзакционная целостность и регулярная отчётность "
              "(расчёт выручки, загрузки поездов), предпочтительна PostgreSQL: она "
              "обеспечивает ACID, внешние ключи и кратно быстрее выполняет "
              "аналитические запросы. Если преобладает чтение готовых заказов и "
              "допустимо дублирование данных карты, выигрыш даёт вложенная схема "
              "MongoDB: она быстрее читает заказ и создаёт его, а также занимает "
              "меньше места. Ссылочная схема MongoDB в данной предметной области "
              "не имеет устойчивых преимуществ: она быстрее PostgreSQL по скорости "
              "загрузки, но по чтению и агрегации уступает и PostgreSQL, и схеме B, "
              "поэтому представляет интерес прежде всего как промежуточная точка "
              "сравнения.")

    para(ctx, "Цель работы достигнута, задачи решены. Вместе с тем результаты имеют "
              "ограничения: замеры выполнены на одной машине, в контейнерах, без "
              "репликации и шардирования; схема B в сценарии выборки по поезду "
              "возвращает заказы, а не билеты; транзакции MongoDB на одиночном узле "
              "недоступны. Эти ограничения определяют направления дальнейшей работы: "
              "развёртывание replica set и шардированного кластера, проверка "
              "масштабирования на нескольких узлах, добавление сценариев смешанной "
              "нагрузки и сравнение с другими СУБД.")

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
    para(ctx, "В приложениях приведены фрагменты исходного кода, иллюстрирующие "
              "методику замеров и устройство слоя доступа к данным. Полный исходный "
              "код проекта находится в каталоге railway-tickets.")

    _appendix_title(ctx, "ПРИЛОЖЕНИЕ А. Серийный режим запуска бенчмарка")
    listing(ctx, "Фрагмент класса BenchMain: цикл повторов и переключение СУБД", BENCH_MAIN)

    _appendix_title(ctx, "ПРИЛОЖЕНИЕ Б. Слой доступа к MongoDB")
    listing(ctx, "Фрагмент класса MongoStore: создание индексов и вставка заказов", MONGO_STORE)

    _appendix_title(ctx, "ПРИЛОЖЕНИЕ В. Слой доступа к PostgreSQL")
    listing(ctx, "Фрагмент класса PostgresStore: DDL схемы bench", POSTGRES_STORE)
