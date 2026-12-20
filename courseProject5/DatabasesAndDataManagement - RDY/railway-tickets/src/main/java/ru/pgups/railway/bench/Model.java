package ru.pgups.railway.bench;

import java.time.LocalDate;
import java.util.List;

/** Логические сущности бенчмарка: одни и те же объекты грузятся и в PostgreSQL, и в MongoDB. */
public final class Model {

    public static final String LONG = "long";
    public static final String SUBURBAN = "suburban";
    public static final String BAGGAGE = "baggage";

    private Model() {
    }

    public record Passenger(long id, String fullName, LocalDate birthDate, String passportNumber) {
    }

    public record Card(long id, String cardNumber, String category, double discountPercent,
                       LocalDate issueDate, long passengerId) {
    }

    /** Билет любого вида; поля, не относящиеся к виду, равны 0 / null */
    public record Ticket(long id, int number, double price, long orderId, String type,
                         String train, int car, int seat, int zone, int validDays, double weightKg) {
    }

    /** Заказ вместе с картой (нужна схеме B для денормализации) и билетами */
    public record Order(long id, String orderNumber, Card card, List<Ticket> tickets) {
    }
}
