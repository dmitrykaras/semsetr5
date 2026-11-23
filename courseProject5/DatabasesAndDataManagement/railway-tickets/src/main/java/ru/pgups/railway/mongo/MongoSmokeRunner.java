package ru.pgups.railway.mongo;

import lombok.RequiredArgsConstructor;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import ru.pgups.railway.mongo.model.*;
import ru.pgups.railway.mongo.repository.*;

import java.time.LocalDate;
import java.util.List;

/**
 * Проверка связки с MongoDB: кладёт один и тот же заказ в схему A и схему B,
 * читает обратно и сравнивает итоговую сумму. Запускается при профиле "mongo".
 */
@Component
@Profile("mongo")
@Order(2)
@RequiredArgsConstructor
public class MongoSmokeRunner implements CommandLineRunner {

    private final PassengerDocRepository passengers;
    private final PassengerCardDocRepository cards;
    private final TicketDocRepository tickets;
    private final OrderDocRepository orders;
    private final OrderEmbeddedDocRepository ordersEmbedded;

    @Override
    public void run(String... args) {
        passengers.deleteAll();
        cards.deleteAll();
        tickets.deleteAll();
        orders.deleteAll();
        ordersEmbedded.deleteAll();

        PassengerDoc p = passengers.save(
                new PassengerDoc(1L, "Иванов Иван Иванович", LocalDate.of(2000, 5, 17), "4010 123456"));
        PassengerCardDoc card = cards.save(
                new PassengerCardDoc(1L, "C-0001", "Студент", 50.0, LocalDate.of(2025, 9, 1), p.getId()));

        TicketDoc t1 = TicketDoc.longDistance(1L, 1001, 3200.0, "016А", 5, 23);
        TicketDoc t2 = TicketDoc.suburban(2L, 1002, 150.0, 3, 30);
        TicketDoc t3 = TicketDoc.baggage(3L, 1003, 400.0, 18.5);

        // --- схема A: билеты отдельно, в них orderId ---
        orders.save(new OrderDoc(1L, "ORD-0001", card.getId()));
        for (TicketDoc t : List.of(t1, t2, t3)) {
            t.setOrderId(1L);
        }
        tickets.saveAll(List.of(t1, t2, t3));

        OrderDoc a = orders.findById(1L).orElseThrow();
        List<TicketDoc> aTickets = tickets.findByOrderId(a.getId());
        double sumA = aTickets.stream().mapToDouble(TicketDoc::getPrice).sum();
        double discA = cards.findById(a.getCardId()).orElseThrow().getDiscountPercent();
        System.out.printf("[mongo] схема A: билетов=%d, сумма=%.2f, со скидкой=%.2f%n",
                aTickets.size(), sumA, sumA * (1 - discA / 100.0));

        // --- схема B: всё внутри одного документа ---
        OrderEmbeddedDoc b = new OrderEmbeddedDoc(2L, "ORD-0002",
                new CardSnapshot(card.getId(), card.getCardNumber(), card.getCategory(), card.getDiscountPercent()),
                new java.util.ArrayList<>());
        for (TicketDoc t : List.of(
                TicketDoc.longDistance(1L, 1001, 3200.0, "016А", 5, 23),
                TicketDoc.suburban(2L, 1002, 150.0, 3, 30),
                TicketDoc.baggage(3L, 1003, 400.0, 18.5))) {
            b.getTickets().add(t);
        }
        ordersEmbedded.save(b);

        OrderEmbeddedDoc bRead = ordersEmbedded.findById(2L).orElseThrow();
        System.out.printf("[mongo] схема B: билетов=%d, сумма=%.2f, со скидкой=%.2f%n",
                bRead.getTickets().size(), bRead.totalPrice(), bRead.totalWithDiscount());
        System.out.println("[mongo] OK. Посмотреть данные: docker exec -it railway-mongo mongosh railway");
    }
}
