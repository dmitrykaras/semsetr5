-- Лабораторная работа №8. Работа с СУБД ClickHouse
-- Создание базы данных и таблицы продаж железнодорожных билетов

CREATE DATABASE IF NOT EXISTS lab1;

CREATE TABLE IF NOT EXISTS lab1.ticket_sales
(
    sale_id     UInt64,
    route       LowCardinality(String),
    seat_class  LowCardinality(String),
    price       Decimal(10, 2),
    quantity    UInt32,
    sale_date   Date,
    region      LowCardinality(String)
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(sale_date)
ORDER BY (sale_date, region, route)
SETTINGS index_granularity = 8192;

DESCRIBE TABLE lab1.ticket_sales;
