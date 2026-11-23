package ru.pgups.railway.mongo;

import lombok.RequiredArgsConstructor;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.core.annotation.Order;
import org.springframework.data.domain.Sort;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.index.Index;
import org.springframework.stereotype.Component;

/**
 * Создаёт индексы явно (чтобы они были видны в отчёте и совпадали с индексами PostgreSQL).
 * Работает только при профиле "mongo", поэтому обычный запуск приложения без MongoDB не ломается.
 */
@Component
@Profile("mongo")
@Order(1)
@RequiredArgsConstructor
public class MongoIndexInitializer implements CommandLineRunner {

    private final MongoTemplate mongo;

    @Override
    public void run(String... args) {
        unique("passengers", "passportNumber");

        unique("passenger_cards", "cardNumber");
        plain("passenger_cards", "passengerId");

        unique("tickets", "ticketNumber");
        plain("tickets", "orderId");
        plain("tickets", "trainNumber");

        unique("orders", "orderNumber");
        plain("orders", "cardId");

        unique("orders_embedded", "orderNumber");
        plain("orders_embedded", "card.cardId");
        plain("orders_embedded", "tickets.trainNumber");
        System.out.println("[mongo] индексы созданы");
    }

    private void unique(String collection, String field) {
        mongo.indexOps(collection).ensureIndex(new Index().on(field, Sort.Direction.ASC).unique());
    }

    private void plain(String collection, String field) {
        mongo.indexOps(collection).ensureIndex(new Index().on(field, Sort.Direction.ASC));
    }
}
