-- 03. УДАЛЕНИЕ СХЕМЫ БАЗЫ ДАННЫХ
-- Порядок: сначала зависимые таблицы
DROP TABLE IF EXISTS "Tickets" CASCADE;
DROP TABLE IF EXISTS "Trips" CASCADE;
DROP TABLE IF EXISTS "Passengers" CASCADE;
DROP TABLE IF EXISTS "Stations" CASCADE;