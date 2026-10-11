-- 01. СОЗДАНИЕ СХЕМЫ БАЗЫ ДАННЫХ
CREATE TABLE "Stations" (
    "ID" SERIAL PRIMARY KEY,
    "Name" VARCHAR(100) NOT NULL UNIQUE,
    "City" VARCHAR(100) NOT NULL
);

CREATE TABLE "Passengers" (
    "ID" SERIAL PRIMARY KEY,
    "FullName" VARCHAR(150) NOT NULL,
    "PassportData" VARCHAR(20)  NOT NULL UNIQUE,
    "Email" VARCHAR(100)
);

CREATE TABLE "Trips" (
    "ID" SERIAL PRIMARY KEY,
    "TrainNumber" VARCHAR(10) NOT NULL,
    "DepartureStationID" INT NOT NULL REFERENCES "Stations"("ID") ON DELETE RESTRICT,
    "ArrivalStationID" INT NOT NULL REFERENCES "Stations"("ID") ON DELETE RESTRICT,
    "DepartureTime" TIMESTAMP NOT NULL,
    "ArrivalTime" TIMESTAMP NOT NULL,
    CONSTRAINT chk_time CHECK ("ArrivalTime" > "DepartureTime")
);

-- Tickets реализует связь M:N между Passengers и Trips
CREATE TABLE "Tickets" (
    "ID" SERIAL PRIMARY KEY,
    "TripID" INT NOT NULL REFERENCES "Trips"("ID")      ON DELETE CASCADE,
    "PassengerID" INT NOT NULL REFERENCES "Passengers"("ID") ON DELETE CASCADE,
    "SeatNumber" INT NOT NULL,
    "Price" DECIMAL(10, 2) NOT NULL CHECK ("Price" > 0),
    "PurchaseTime" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_trip_seat UNIQUE ("TripID", "SeatNumber")
);