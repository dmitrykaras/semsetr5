package ru.pgups.railway.bench;

import com.mongodb.ConnectionString;
import com.mongodb.MongoClientSettings;
import com.mongodb.WriteConcern;
import com.mongodb.client.MongoClient;
import com.mongodb.client.MongoClients;
import com.mongodb.client.MongoCollection;
import com.mongodb.client.MongoDatabase;
import com.mongodb.client.model.Accumulators;
import com.mongodb.client.model.Aggregates;
import com.mongodb.client.model.Filters;
import com.mongodb.client.model.IndexOptions;
import com.mongodb.client.model.Indexes;
import com.mongodb.client.model.InsertManyOptions;
import com.mongodb.client.model.Updates;
import org.bson.Document;
import org.bson.conversions.Bson;
import ru.pgups.railway.bench.Model.Card;
import ru.pgups.railway.bench.Model.Order;
import ru.pgups.railway.bench.Model.Passenger;
import ru.pgups.railway.bench.Model.Ticket;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Date;
import java.util.List;
import java.util.concurrent.TimeUnit;

/**
 * MongoDB, нативный драйвер.
 * embedded = false: схема A (ссылочная: orders, tickets, passenger_cards, passengers).
 * embedded = true : схема B (orders_embedded: карта и билеты внутри заказа).
 * Варианты лежат в РАЗНЫХ базах, чтобы размеры на диске считались отдельно.
 */
public final class MongoStore implements Store {

    private static final InsertManyOptions UNORDERED = new InsertManyOptions().ordered(false);

    private final MongoClient client;
    private final MongoDatabase db;
    private final boolean embedded;

    public MongoStore(String uri, String dbName, boolean embedded, boolean strictDurability) {
        MongoClientSettings settings = MongoClientSettings.builder()
                .applyConnectionString(new ConnectionString(uri))
                .writeConcern(strictDurability ? WriteConcern.JOURNALED : WriteConcern.W1)
                .build();
        this.client = MongoClients.create(settings);
        this.db = client.getDatabase(dbName);
        this.embedded = embedded;
    }

    @Override
    public String db() {
        return "mongodb";
    }

    @Override
    public String variant() {
        return embedded ? "mongo_B_embedded" : "mongo_A_referenced";
    }

    private MongoCollection<Document> col(String name) {
        return db.getCollection(name);
    }

    @Override
    public void reset() {
        db.drop();
        IndexOptions unique = new IndexOptions().unique(true);
        col("passengers").createIndex(Indexes.ascending("passportNumber"), unique);
        col("passenger_cards").createIndex(Indexes.ascending("cardNumber"), unique);
        col("passenger_cards").createIndex(Indexes.ascending("passengerId"));
        if (embedded) {
            col("orders_embedded").createIndex(Indexes.ascending("orderNumber"), unique);
            col("orders_embedded").createIndex(Indexes.ascending("card.cardId"));
            col("orders_embedded").createIndex(Indexes.ascending("tickets.trainNumber"));
        } else {
            col("orders").createIndex(Indexes.ascending("orderNumber"), unique);
            col("orders").createIndex(Indexes.ascending("cardId"));
            col("tickets").createIndex(Indexes.ascending("ticketNumber"), unique);
            col("tickets").createIndex(Indexes.ascending("orderId"));
            // как индекс на таблице long_distance_tickets: только документы, где поле есть
            col("tickets").createIndex(Indexes.ascending("trainNumber"), new IndexOptions().sparse(true));
        }
    }

    private static Date date(LocalDate d) {
        return Date.from(d.atStartOfDay(ZoneOffset.UTC).toInstant());
    }

    private static Document ticketDoc(Ticket t, boolean inOrder) {
        Document d = new Document(inOrder ? "id" : "_id", t.id())
                .append("ticketNumber", t.number())
                .append("price", t.price())
                .append("type", t.type());
        if (!inOrder) d.append("orderId", t.orderId());
        switch (t.type()) {
            case Model.LONG -> d.append("trainNumber", t.train())
                    .append("carNumber", t.car())
                    .append("seatNumber", t.seat());
            case Model.SUBURBAN -> d.append("zone", t.zone()).append("validDays", t.validDays());
            default -> d.append("weightKg", t.weightKg());
        }
        return d;
    }

    @Override
    public void insertPassengers(List<Passenger> list) {
        List<Document> docs = new ArrayList<>(list.size());
        for (Passenger p : list) {
            docs.add(new Document("_id", p.id())
                    .append("fullName", p.fullName())
                    .append("birthDate", date(p.birthDate()))
                    .append("passportNumber", p.passportNumber()));
        }
        col("passengers").insertMany(docs, UNORDERED);
    }

    @Override
    public void insertCards(List<Card> list) {
        List<Document> docs = new ArrayList<>(list.size());
        for (Card k : list) {
            docs.add(new Document("_id", k.id())
                    .append("cardNumber", k.cardNumber())
                    .append("category", k.category())
                    .append("discountPercent", k.discountPercent())
                    .append("issueDate", date(k.issueDate()))
                    .append("passengerId", k.passengerId()));
        }
        col("passenger_cards").insertMany(docs, UNORDERED);
    }

    @Override
    public void insertOrders(List<Order> list) {
        if (embedded) {
            List<Document> docs = new ArrayList<>(list.size());
            for (Order o : list) {
                List<Document> tickets = new ArrayList<>(o.tickets().size());
                for (Ticket t : o.tickets()) tickets.add(ticketDoc(t, true));
                Card k = o.card();
                docs.add(new Document("_id", o.id())
                        .append("orderNumber", o.orderNumber())
                        .append("card", new Document("cardId", k.id())
                                .append("cardNumber", k.cardNumber())
                                .append("category", k.category())
                                .append("discountPercent", k.discountPercent()))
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
            // две отдельные операции: без replica set многодокументных транзакций в MongoDB нет
            col("orders").insertMany(orderDocs, UNORDERED);
            col("tickets").insertMany(ticketDocs, UNORDERED);
        }
    }

    @Override
    public int orderFull(long orderId) {
        Document d;
        if (embedded) {
            d = col("orders_embedded").find(Filters.eq("_id", orderId)).first();
        } else {
            List<Bson> pipeline = List.of(
                    Aggregates.match(Filters.eq("_id", orderId)),
                    Aggregates.lookup("passenger_cards", "cardId", "_id", "card"),
                    Aggregates.lookup("tickets", "_id", "orderId", "tickets"));
            d = col("orders").aggregate(pipeline).first();
        }
        return d == null ? 0 : ((List<?>) d.get("tickets")).size();
    }

    @Override
    public int ticketsByTrain(String train) {
        if (embedded) {
            return col("orders_embedded").find(Filters.eq("tickets.trainNumber", train))
                    .into(new ArrayList<>()).size();
        }
        return col("tickets").find(Filters.eq("trainNumber", train)).into(new ArrayList<>()).size();
    }

    @Override
    public int ordersOfCard(long cardId) {
        if (embedded) {
            return col("orders_embedded").find(Filters.eq("card.cardId", cardId)).into(new ArrayList<>()).size();
        }
        return col("orders").find(Filters.eq("cardId", cardId)).into(new ArrayList<>()).size();
    }

    private static Document revenueExpr(String price, String discount) {
        Document factor = new Document("$subtract",
                Arrays.asList(1, new Document("$divide", Arrays.asList(discount, 100))));
        return new Document("$multiply", Arrays.asList(price, factor));
    }

    @Override
    public long revenueChecksum() {
        List<Document> result;
        if (embedded) {
            List<Bson> pipeline = List.of(
                    Aggregates.unwind("$tickets"),
                    Aggregates.group("$card.category",
                            Accumulators.sum("revenue", revenueExpr("$tickets.price", "$card.discountPercent"))));
            result = col("orders_embedded").aggregate(pipeline).allowDiskUse(true)
                    .maxTime(60, TimeUnit.MINUTES).into(new ArrayList<>());
        } else {
            List<Bson> pipeline = List.of(
                    Aggregates.lookup("passenger_cards", "cardId", "_id", "c"),
                    Aggregates.unwind("$c"),
                    Aggregates.lookup("tickets", "_id", "orderId", "t"),
                    Aggregates.unwind("$t"),
                    Aggregates.group("$c.category",
                            Accumulators.sum("revenue", revenueExpr("$t.price", "$c.discountPercent"))));
            result = col("orders").aggregate(pipeline).allowDiskUse(true)
                    .maxTime(60, TimeUnit.MINUTES).into(new ArrayList<>());
        }
        double total = 0;
        for (Document d : result) total += ((Number) d.get("revenue")).doubleValue();
        return Math.round(total * 100);
    }

    @Override
    public void updateTicketPrice(long ticketId, double price) {
        if (embedded) {
            col("orders_embedded").updateOne(
                    Filters.and(Filters.eq("_id", ticketId / 10), Filters.eq("tickets.id", ticketId)),
                    Updates.set("tickets.$.price", price));
        } else {
            col("tickets").updateOne(Filters.eq("_id", ticketId), Updates.set("price", price));
        }
    }

    @Override
    public long sizeBytes() {
        // без fsync WiredTiger ещё не записал данные в файлы и dbStats занижает размер
        client.getDatabase("admin").runCommand(new Document("fsync", 1));
        Document stats = db.runCommand(new Document("dbStats", 1));
        return ((Number) stats.get("storageSize")).longValue() + ((Number) stats.get("indexSize")).longValue();
    }

    @Override
    public void close() {
        client.close();
    }
}
