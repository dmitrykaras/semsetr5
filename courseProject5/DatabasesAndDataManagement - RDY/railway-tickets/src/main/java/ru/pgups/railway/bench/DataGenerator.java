package ru.pgups.railway.bench;

import ru.pgups.railway.bench.Model.Card;
import ru.pgups.railway.bench.Model.Order;
import ru.pgups.railway.bench.Model.Passenger;
import ru.pgups.railway.bench.Model.Ticket;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.SplittableRandom;

/**
 * Детерминированный генератор: любая запись полностью определяется seed и своим id,
 * поэтому PostgreSQL и MongoDB получают ПОБАЙТНО одинаковые логические данные
 * (в разных запусках, в любом порядке).
 *
 * Пропорции: пассажиров = заказов/2 (минимум 10), карта у каждого пассажира одна,
 * в заказе 1..5 билетов (в среднем 3): 60% дальнего следования, 30% пригородных, 10% багажных.
 * Число разных поездов растёт вместе с объёмом (заказов/200), поэтому выборка «билеты поезда»
 * возвращает примерно одинаковое число строк на любом масштабе.
 */
public final class DataGenerator {

    private static final String[] LAST = {"Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов",
            "Васильев", "Соколов", "Михайлов", "Новиков", "Фёдоров", "Морозов", "Волков", "Алексеев",
            "Лебедев", "Семёнов", "Егоров", "Павлов", "Козлов", "Степанов"};
    private static final String[] FIRST = {"Иван", "Пётр", "Алексей", "Дмитрий", "Сергей", "Андрей",
            "Михаил", "Николай", "Артём", "Максим", "Анна", "Мария", "Елена", "Ольга", "Наталья",
            "Екатерина", "Татьяна", "Ирина", "Светлана", "Юлия"};
    private static final String[] PATR = {"Иванович", "Петрович", "Алексеевич", "Дмитриевич", "Сергеевич",
            "Андреевич", "Михайлович", "Николаевич", "Артёмович", "Максимович"};
    private static final String[] CATEGORY = {"Взрослый", "Студент", "Пенсионер", "Школьник"};
    private static final double[] DISCOUNT = {0, 50, 40, 25};
    private static final int[] VALID_DAYS = {1, 7, 30, 90};

    public final long seed;
    public final long orders;
    public final long passengers;
    public final long cards;
    public final int trains;

    public DataGenerator(long seed, long orders) {
        this.seed = seed;
        this.orders = orders;
        this.passengers = Math.max(10, orders / 2);
        this.cards = passengers;
        this.trains = (int) Math.max(20, orders / 200);
    }

    public static String train(int n) {
        return "T%05d".formatted(n);
    }

    private SplittableRandom rnd(long kind, long id) {
        return new SplittableRandom(seed * 1_000_003L + kind * 0x9E3779B97F4A7C15L + id * 0xBF58476D1CE4E5B9L);
    }

    public Passenger passenger(long id) {
        SplittableRandom r = rnd(1, id);
        String name = LAST[r.nextInt(LAST.length)] + " " + FIRST[r.nextInt(FIRST.length)]
                + " " + PATR[r.nextInt(PATR.length)];
        LocalDate birth = LocalDate.of(1950, 1, 1).plusDays(r.nextInt(20000));
        String passport = "%04d %06d".formatted(4000 + id / 1_000_000, id % 1_000_000);
        return new Passenger(id, name, birth, passport);
    }

    public Card card(long id) {
        SplittableRandom r = rnd(2, id);
        int x = r.nextInt(100);
        int k = x < 50 ? 0 : x < 70 ? 1 : x < 90 ? 2 : 3;
        LocalDate issue = LocalDate.of(2020, 1, 1).plusDays(r.nextInt(2500));
        return new Card(id, "C-%08d".formatted(id), CATEGORY[k], DISCOUNT[k], issue, id);
    }

    public Order order(long id) {
        SplittableRandom r = rnd(3, id);
        long cardId = 1 + r.nextLong(cards);
        int count = 1 + r.nextInt(5);
        List<Ticket> tickets = new ArrayList<>(count);
        for (int j = 1; j <= count; j++) {
            long tid = id * 10 + j;
            int x = r.nextInt(100);
            if (x < 60) {
                String train = train(1 + r.nextInt(trains));
                int car = 1 + r.nextInt(16);
                int seat = 1 + r.nextInt(54);
                double price = 500 + r.nextInt(60) * 100;
                tickets.add(new Ticket(tid, (int) tid, price, id, Model.LONG, train, car, seat, 0, 0, 0));
            } else if (x < 90) {
                int zone = 1 + r.nextInt(6);
                int days = VALID_DAYS[r.nextInt(VALID_DAYS.length)];
                double price = 50 + zone * 20 + days * 10;
                tickets.add(new Ticket(tid, (int) tid, price, id, Model.SUBURBAN, null, 0, 0, zone, days, 0));
            } else {
                double weight = 1 + r.nextInt(60);
                double price = 100 + weight * 10;
                tickets.add(new Ticket(tid, (int) tid, price, id, Model.BAGGAGE, null, 0, 0, 0, 0, weight));
            }
        }
        return new Order(id, "ORD-%08d".formatted(id), card(cardId), tickets);
    }

    public List<Passenger> passengers(long from, long to) {
        List<Passenger> list = new ArrayList<>((int) (to - from + 1));
        for (long id = from; id <= to; id++) list.add(passenger(id));
        return list;
    }

    public List<Card> cards(long from, long to) {
        List<Card> list = new ArrayList<>((int) (to - from + 1));
        for (long id = from; id <= to; id++) list.add(card(id));
        return list;
    }

    public List<Order> orders(long from, long to) {
        List<Order> list = new ArrayList<>((int) (to - from + 1));
        for (long id = from; id <= to; id++) list.add(order(id));
        return list;
    }
}
