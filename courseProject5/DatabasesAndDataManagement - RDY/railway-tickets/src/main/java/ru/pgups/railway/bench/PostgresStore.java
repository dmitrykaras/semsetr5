package ru.pgups.railway.bench;

import ru.pgups.railway.bench.Model.Card;
import ru.pgups.railway.bench.Model.Order;
import ru.pgups.railway.bench.Model.Passenger;
import ru.pgups.railway.bench.Model.Ticket;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.List;

/**
 * PostgreSQL через «голый» JDBC. Схема bench повторяет то, что Hibernate создаёт для приложения:
 * иерархия билетов JOINED (tickets + три таблицы-наследника), внешние ключи, уникальные индексы.
 */
public final class PostgresStore implements Store {

    private static final String[] DDL = {
            "DROP SCHEMA IF EXISTS bench CASCADE",
            "CREATE SCHEMA bench",
            "CREATE TABLE bench.passengers (id BIGINT PRIMARY KEY, full_name VARCHAR(255) NOT NULL, "
                    + "birth_date DATE NOT NULL, passport_number VARCHAR(32) NOT NULL UNIQUE)",
            "CREATE TABLE bench.passenger_cards (id BIGINT PRIMARY KEY, card_number VARCHAR(32) NOT NULL UNIQUE, "
                    + "category VARCHAR(32) NOT NULL, discount_percent DOUBLE PRECISION NOT NULL, "
                    + "issue_date DATE NOT NULL, passenger_id BIGINT NOT NULL REFERENCES bench.passengers(id))",
            "CREATE INDEX ON bench.passenger_cards(passenger_id)",
            "CREATE TABLE bench.orders (id BIGINT PRIMARY KEY, order_number VARCHAR(32) NOT NULL UNIQUE, "
                    + "card_id BIGINT NOT NULL REFERENCES bench.passenger_cards(id))",
            "CREATE INDEX ON bench.orders(card_id)",
            "CREATE TABLE bench.tickets (id BIGINT PRIMARY KEY, ticket_number INTEGER NOT NULL UNIQUE, "
                    + "price DOUBLE PRECISION NOT NULL, order_id BIGINT REFERENCES bench.orders(id))",
            "CREATE INDEX ON bench.tickets(order_id)",
            "CREATE TABLE bench.long_distance_tickets (id BIGINT PRIMARY KEY REFERENCES bench.tickets(id), "
                    + "train_number VARCHAR(16) NOT NULL, car_number INTEGER NOT NULL, seat_number INTEGER NOT NULL)",
            "CREATE INDEX ON bench.long_distance_tickets(train_number)",
            "CREATE TABLE bench.suburban_tickets (id BIGINT PRIMARY KEY REFERENCES bench.tickets(id), "
                    + "zone INTEGER NOT NULL, valid_days INTEGER NOT NULL)",
            "CREATE TABLE bench.baggage_tickets (id BIGINT PRIMARY KEY REFERENCES bench.tickets(id), "
                    + "weight_kg DOUBLE PRECISION NOT NULL)"
    };

    private static final String[] TABLES = {"passengers", "passenger_cards", "orders", "tickets",
            "long_distance_tickets", "suburban_tickets", "baggage_tickets"};

    private static final int ORDER_FULL_COLS = 14;
    private static final int BY_TRAIN_COLS = 7;

    private final Connection c;
    private PreparedStatement psPassenger, psCard, psOrder, psTicket, psLong, psSuburban, psBaggage;
    private PreparedStatement qOrderFull, qByTrain, qByCard, qUpdate, qRevenue;

    @FunctionalInterface
    private interface SqlWork {
        void run() throws SQLException;
    }

    public PostgresStore(String url, String user, String password, boolean strictDurability) throws SQLException {
        c = DriverManager.getConnection(url, user, password);
        c.setAutoCommit(true);
        if (!strictDurability) {
            try (Statement s = c.createStatement()) {
                s.execute("SET synchronous_commit = off");
            }
        }
    }

    @Override
    public String db() {
        return "postgresql";
    }

    @Override
    public String variant() {
        return "pg_joined";
    }

    @Override
    public void reset() throws SQLException {
        try (Statement s = c.createStatement()) {
            for (String sql : DDL) s.execute(sql);
        }
        psPassenger = c.prepareStatement(
                "INSERT INTO bench.passengers(id, full_name, birth_date, passport_number) VALUES (?,?,?,?)");
        psCard = c.prepareStatement("INSERT INTO bench.passenger_cards"
                + "(id, card_number, category, discount_percent, issue_date, passenger_id) VALUES (?,?,?,?,?,?)");
        psOrder = c.prepareStatement("INSERT INTO bench.orders(id, order_number, card_id) VALUES (?,?,?)");
        psTicket = c.prepareStatement(
                "INSERT INTO bench.tickets(id, ticket_number, price, order_id) VALUES (?,?,?,?)");
        psLong = c.prepareStatement("INSERT INTO bench.long_distance_tickets"
                + "(id, train_number, car_number, seat_number) VALUES (?,?,?,?)");
        psSuburban = c.prepareStatement(
                "INSERT INTO bench.suburban_tickets(id, zone, valid_days) VALUES (?,?,?)");
        psBaggage = c.prepareStatement("INSERT INTO bench.baggage_tickets(id, weight_kg) VALUES (?,?)");

        qOrderFull = c.prepareStatement(
                "SELECT o.id, o.order_number, c.card_number, c.category, c.discount_percent, "
                        + "t.id, t.ticket_number, t.price, l.train_number, l.car_number, l.seat_number, "
                        + "s.zone, s.valid_days, b.weight_kg "
                        + "FROM bench.orders o "
                        + "JOIN bench.passenger_cards c ON c.id = o.card_id "
                        + "LEFT JOIN bench.tickets t ON t.order_id = o.id "
                        + "LEFT JOIN bench.long_distance_tickets l ON l.id = t.id "
                        + "LEFT JOIN bench.suburban_tickets s ON s.id = t.id "
                        + "LEFT JOIN bench.baggage_tickets b ON b.id = t.id "
                        + "WHERE o.id = ?");
        qByTrain = c.prepareStatement(
                "SELECT t.id, t.ticket_number, t.price, t.order_id, l.train_number, l.car_number, l.seat_number "
                        + "FROM bench.long_distance_tickets l JOIN bench.tickets t ON t.id = l.id "
                        + "WHERE l.train_number = ?");
        qByCard = c.prepareStatement("SELECT id, order_number FROM bench.orders WHERE card_id = ?");
        qUpdate = c.prepareStatement("UPDATE bench.tickets SET price = ? WHERE id = ?");
        qRevenue = c.prepareStatement(
                "SELECT c.category, SUM(t.price * (1 - c.discount_percent / 100.0)) "
                        + "FROM bench.tickets t "
                        + "JOIN bench.orders o ON o.id = t.order_id "
                        + "JOIN bench.passenger_cards c ON c.id = o.card_id "
                        + "GROUP BY c.category");
    }

    private void tx(SqlWork work) throws SQLException {
        c.setAutoCommit(false);
        try {
            work.run();
            c.commit();
        } catch (SQLException | RuntimeException e) {
            c.rollback();
            throw e;
        } finally {
            c.setAutoCommit(true);
        }
    }

    @Override
    public void insertPassengers(List<Passenger> list) throws SQLException {
        tx(() -> {
            for (Passenger p : list) {
                psPassenger.setLong(1, p.id());
                psPassenger.setString(2, p.fullName());
                psPassenger.setDate(3, java.sql.Date.valueOf(p.birthDate()));
                psPassenger.setString(4, p.passportNumber());
                psPassenger.addBatch();
            }
            psPassenger.executeBatch();
        });
    }

    @Override
    public void insertCards(List<Card> list) throws SQLException {
        tx(() -> {
            for (Card k : list) {
                psCard.setLong(1, k.id());
                psCard.setString(2, k.cardNumber());
                psCard.setString(3, k.category());
                psCard.setDouble(4, k.discountPercent());
                psCard.setDate(5, java.sql.Date.valueOf(k.issueDate()));
                psCard.setLong(6, k.passengerId());
                psCard.addBatch();
            }
            psCard.executeBatch();
        });
    }

    @Override
    public void insertOrders(List<Order> list) throws SQLException {
        tx(() -> {
            for (Order o : list) {
                psOrder.setLong(1, o.id());
                psOrder.setString(2, o.orderNumber());
                psOrder.setLong(3, o.card().id());
                psOrder.addBatch();
            }
            psOrder.executeBatch();

            for (Order o : list) {
                for (Ticket t : o.tickets()) {
                    psTicket.setLong(1, t.id());
                    psTicket.setInt(2, t.number());
                    psTicket.setDouble(3, t.price());
                    psTicket.setLong(4, t.orderId());
                    psTicket.addBatch();
                }
            }
            psTicket.executeBatch();

            for (Order o : list) {
                for (Ticket t : o.tickets()) {
                    switch (t.type()) {
                        case Model.LONG -> {
                            psLong.setLong(1, t.id());
                            psLong.setString(2, t.train());
                            psLong.setInt(3, t.car());
                            psLong.setInt(4, t.seat());
                            psLong.addBatch();
                        }
                        case Model.SUBURBAN -> {
                            psSuburban.setLong(1, t.id());
                            psSuburban.setInt(2, t.zone());
                            psSuburban.setInt(3, t.validDays());
                            psSuburban.addBatch();
                        }
                        default -> {
                            psBaggage.setLong(1, t.id());
                            psBaggage.setDouble(2, t.weightKg());
                            psBaggage.addBatch();
                        }
                    }
                }
            }
            psLong.executeBatch();
            psSuburban.executeBatch();
            psBaggage.executeBatch();
        });
    }

    @Override
    public void afterLoad() throws SQLException {
        try (Statement s = c.createStatement()) {
            for (String t : TABLES) s.execute("ANALYZE bench." + t);
        }
    }

    @Override
    public int orderFull(long orderId) throws SQLException {
        qOrderFull.setLong(1, orderId);
        try (ResultSet rs = qOrderFull.executeQuery()) {
            int n = 0;
            while (rs.next()) {
                n++;
                for (int i = 1; i <= ORDER_FULL_COLS; i++) rs.getObject(i);
            }
            return n;
        }
    }

    @Override
    public int ticketsByTrain(String train) throws SQLException {
        qByTrain.setString(1, train);
        try (ResultSet rs = qByTrain.executeQuery()) {
            int n = 0;
            while (rs.next()) {
                n++;
                for (int i = 1; i <= BY_TRAIN_COLS; i++) rs.getObject(i);
            }
            return n;
        }
    }

    @Override
    public int ordersOfCard(long cardId) throws SQLException {
        qByCard.setLong(1, cardId);
        try (ResultSet rs = qByCard.executeQuery()) {
            int n = 0;
            while (rs.next()) {
                n++;
                rs.getObject(1);
                rs.getObject(2);
            }
            return n;
        }
    }

    @Override
    public long revenueChecksum() throws SQLException {
        double total = 0;
        try (ResultSet rs = qRevenue.executeQuery()) {
            while (rs.next()) total += rs.getDouble(2);
        }
        return Math.round(total * 100);
    }

    @Override
    public void updateTicketPrice(long ticketId, double price) throws SQLException {
        qUpdate.setDouble(1, price);
        qUpdate.setLong(2, ticketId);
        qUpdate.executeUpdate();
    }

    @Override
    public long sizeBytes() throws SQLException {
        try (Statement s = c.createStatement();
             ResultSet rs = s.executeQuery("SELECT COALESCE(SUM(pg_total_relation_size(c.oid)), 0) "
                     + "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                     + "WHERE n.nspname = 'bench' AND c.relkind = 'r'")) {
            rs.next();
            return rs.getLong(1);
        }
    }

    @Override
    public void close() throws SQLException {
        c.close();
    }
}
