-- Запросы к таблице продаж железнодорожных билетов

-- 1. Выручка и количество проданных билетов по классам обслуживания
SELECT
    seat_class,
    count() AS sales_count,
    sum(quantity) AS tickets_sold,
    round(sum(price * quantity), 2) AS total_revenue
FROM lab1.ticket_sales
GROUP BY seat_class
ORDER BY total_revenue DESC;

-- 2. Продажи по регионам оформления билетов
SELECT
    region,
    count() AS sales_count,
    sum(quantity) AS tickets_sold,
    round(avg(price), 2) AS avg_price,
    round(sum(price * quantity), 2) AS revenue
FROM lab1.ticket_sales
GROUP BY region
ORDER BY revenue DESC;

-- 3. Фильтрация по классу места и дате продажи
SELECT
    sale_date,
    route,
    price,
    quantity,
    price * quantity AS revenue
FROM lab1.ticket_sales
WHERE seat_class = 'Купе'
  AND sale_date >= '2026-01-15'
ORDER BY revenue DESC;

-- 4. Минимальная, максимальная, средняя и медианная цена по классам
SELECT
    seat_class,
    min(price) AS min_price,
    max(price) AS max_price,
    round(avg(price), 2) AS avg_price,
    round(median(price), 2) AS median_price
FROM lab1.ticket_sales
GROUP BY seat_class;

-- 5. Топ-3 самых дорогих билетов
SELECT
    route,
    seat_class,
    price
FROM lab1.ticket_sales
ORDER BY price DESC
LIMIT 3;

-- 6. Итоговый отчёт: выручка по датам, классам и регионам
SELECT
    toDate(sale_date) AS date,
    seat_class,
    region,
    count() AS sales_count,
    sum(quantity) AS tickets_sold,
    round(sum(price * quantity), 2) AS daily_revenue,
    round(avg(price), 2) AS avg_ticket_price
FROM lab1.ticket_sales
GROUP BY date, seat_class, region
ORDER BY date DESC, daily_revenue DESC
LIMIT 20;
