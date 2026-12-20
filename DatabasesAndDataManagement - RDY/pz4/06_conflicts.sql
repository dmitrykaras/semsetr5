-- Подготовка
DELETE FROM "Tickets" WHERE "ID" = 900 OR ("TripID" = 1 AND "SeatNumber" IN (41, 42));
INSERT INTO "Tickets" ("ID", "TripID", "PassengerID", "SeatNumber", "Price") VALUES (900, 1, 1, 43, 2500);
UPDATE "Trips" SET "FreeSeats" = 2 WHERE "ID" = 1;

-- Сценарий 1 без защиты: A и B читают FreeSeats (2), затем каждый пишет 1
SELECT "FreeSeats" FROM "Trips" WHERE "ID" = 1;                       -- A и B: 2
INSERT INTO "Tickets" ("TripID", "PassengerID", "SeatNumber", "Price") VALUES (1, 1, 41, 3000);  -- A
INSERT INTO "Tickets" ("TripID", "PassengerID", "SeatNumber", "Price") VALUES (1, 2, 42, 3000);  -- B
UPDATE "Trips" SET "FreeSeats" = 1 WHERE "ID" = 1;                    -- A, затем B
-- итог: FreeSeats = 1 при двух проданных билетах

-- Сценарий 1 с блокировкой (сначала вернуть исходные данные)
BEGIN;                                                          -- A и B
SELECT "FreeSeats" FROM "Trips" WHERE "ID" = 1 FOR UPDATE;          -- B ждёт, пока A не сделает COMMIT
INSERT INTO "Tickets" ("TripID", "PassengerID", "SeatNumber", "Price") VALUES (1, 1, 41, 3000);
UPDATE "Trips" SET "FreeSeats" = "FreeSeats" - 1 WHERE "ID" = 1;
COMMIT;                                                         -- затем то же для B (место 42)
-- итог: FreeSeats = 0

-- Сценарий 2 без защиты
UPDATE "Tickets" SET "SeatNumber" = 43, "Price" = 2000 WHERE "ID" = 900;   -- A
UPDATE "Tickets" SET "SeatNumber" = 44, "Price" = 2500 WHERE "ID" = 900;   -- B, итог: 44, 2500

-- Сценарий 2 с версией (сначала вернуть: место 43, цена 2500, Version = 1)
UPDATE "Tickets" SET "Price" = 2000, "Version" = 2 WHERE "ID" = 900 AND "Version" = 1;  -- A: UPDATE 1
UPDATE "Tickets" SET "SeatNumber" = 44, "Price" = 2500, "Version" = 2
WHERE "ID" = 900 AND "Version" = 1;                                    -- B: UPDATE 0, конфликт
UPDATE "Tickets" SET "SeatNumber" = 44, "Version" = 3 WHERE "ID" = 900 AND "Version" = 2;  -- B повторно: 44, 2000
