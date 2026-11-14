package ru.pgups.railway.service;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import ru.pgups.railway.model.Order;
import ru.pgups.railway.model.PassengerCard;
import ru.pgups.railway.model.Ticket;
import ru.pgups.railway.repository.OrderRepository;
import ru.pgups.railway.repository.PassengerCardRepository;
import ru.pgups.railway.repository.TicketRepository;

import java.util.ArrayList;
import java.util.List;

/**
 * Сервис заказов. Сохранение заказа и привязка билетов выполняются в одной транзакции,
 * поэтому либо применяются все изменения, либо ни одного.
 */
@Service
@RequiredArgsConstructor
public class OrderService {

    private final OrderRepository orders;
    private final PassengerCardRepository cards;
    private final TicketRepository tickets;

    /** Создаёт заказ (id == null) или изменяет существующий. */
    @Transactional
    public void save(Long id, String orderNumber, Long cardId, List<Long> ticketIds) {
        PassengerCard card = cards.findById(cardId)
                .orElseThrow(() -> new IllegalArgumentException("Карта не найдена: " + cardId));

        Order order = (id == null)
                ? new Order()
                : orders.findById(id).orElseThrow(() -> new IllegalArgumentException("Заказ не найден: " + id));
        order.setOrderNumber(orderNumber);
        order.setCard(card);
        order = orders.saveAndFlush(order);

        // освобождаем прежние билеты заказа и привязываем выбранные
        for (Ticket t : new ArrayList<>(order.getTickets())) {
            t.setTicketOrder(null);
        }
        order.getTickets().clear();
        if (ticketIds != null && !ticketIds.isEmpty()) {
            for (Ticket t : tickets.findAllById(ticketIds)) {
                order.addTicket(t);
            }
        }
    }

    /** Удаляет заказ, освобождая его билеты. */
    @Transactional
    public void delete(Long id) {
        orders.findById(id).ifPresent(order -> {
            for (Ticket t : new ArrayList<>(order.getTickets())) {
                t.setTicketOrder(null);
            }
            orders.delete(order);
        });
    }
}
