package ru.pgups.railway.bench;

import ru.pgups.railway.bench.Model.Card;
import ru.pgups.railway.bench.Model.Order;
import ru.pgups.railway.bench.Model.Passenger;

import java.util.List;

/** Общий интерфейс «хранилища»: бенчмарк гоняет одни и те же сценарии через любую реализацию. */
public interface Store extends AutoCloseable {

    /** postgresql или mongodb */
    String db();

    /** Вариант схемы: pg_joined, mongo_A_referenced, mongo_B_embedded */
    String variant();

    /** Удаляет старые данные и создаёт схему и индексы заново */
    void reset() throws Exception;

    void insertPassengers(List<Passenger> list) throws Exception;

    void insertCards(List<Card> list) throws Exception;

    /** Вставляет заказы вместе с билетами (в PostgreSQL одной транзакцией на вызов) */
    void insertOrders(List<Order> list) throws Exception;

    /** Вызывается после загрузки, время не замеряется (например, ANALYZE) */
    default void afterLoad() throws Exception {
    }

    /** Заказ + карта + все билеты по id заказа; возвращает число прочитанных строк/билетов */
    int orderFull(long orderId) throws Exception;

    /** Билеты дальнего следования по номеру поезда; возвращает число найденных записей */
    int ticketsByTrain(String train) throws Exception;

    /** Заказы карты; возвращает число найденных заказов */
    int ordersOfCard(long cardId) throws Exception;

    /** Выручка с учётом скидки по категориям карт; возвращает сумму в копейках (для сверки БД между собой) */
    long revenueChecksum() throws Exception;

    void updateTicketPrice(long ticketId, double price) throws Exception;

    default void createOrder(Order order) throws Exception {
        insertOrders(List.of(order));
    }

    /** Размер данных и индексов на диске, байт */
    long sizeBytes() throws Exception;

    @Override
    void close() throws Exception;
}
