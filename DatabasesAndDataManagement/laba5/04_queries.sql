-- 04. ЗАПРОСЫ
-- Запрос 1. Выручка и число проданных билетов по каждому рейсу
-- (LEFT JOIN: рейс без билетов тоже попадает в результат)
SELECT tr."TrainNumber",
       COUNT(t."ID")                AS "TicketsSold",
       COALESCE(SUM(t."Price"), 0)  AS "TotalRevenue"
FROM "Trips" tr
LEFT JOIN "Tickets" t ON tr."ID" = t."TripID"
GROUP BY tr."ID", tr."TrainNumber"
ORDER BY "TotalRevenue" DESC;

-- Запрос 2. Рейсы Санкт-Петербург -> Москва с временем в пути
SELECT tr."TrainNumber",
       s_dep."Name" AS "Departure",
       s_arr."Name" AS "Arrival",
       tr."DepartureTime",
       AGE(tr."ArrivalTime", tr."DepartureTime") AS "TravelTime"
FROM "Trips" tr
JOIN "Stations" s_dep ON tr."DepartureStationID" = s_dep."ID"
JOIN "Stations" s_arr ON tr."ArrivalStationID"   = s_arr."ID"
WHERE s_dep."City" = 'Санкт-Петербург' AND s_arr."City" = 'Москва';

-- Запрос 3. Пассажиры рейса №1 и их места
SELECT p."FullName", p."PassportData", t."SeatNumber"
FROM "Tickets" t
JOIN "Passengers" p ON t."PassengerID" = p."ID"
WHERE t."TripID" = 1
ORDER BY t."SeatNumber";

-- Запрос 4. История покупок пассажиров (связь M:N: пассажир - билет - рейс)
SELECT p."FullName", tr."TrainNumber", t."SeatNumber", t."Price", t."PurchaseTime"
FROM "Tickets" t
JOIN "Passengers" p ON t."PassengerID" = p."ID"
JOIN "Trips" tr     ON t."TripID"      = tr."ID"
ORDER BY p."FullName", t."PurchaseTime";