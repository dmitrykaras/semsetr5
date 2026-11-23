package ru.pgups.railway.mongo.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

import java.util.ArrayList;
import java.util.List;

/**
 * Схема B (с вложением): заказ содержит копию карты и ВСЕ свои билеты.
 * Весь заказ читается и пишется одной операцией без JOIN / $lookup.
 */
@Document("orders_embedded")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class OrderEmbeddedDoc {

    @Id
    private Long id;
    private String orderNumber;
    private CardSnapshot card;
    private List<TicketDoc> tickets = new ArrayList<>();

    public double totalPrice() {
        return tickets.stream().mapToDouble(TicketDoc::getPrice).sum();
    }

    public double totalWithDiscount() {
        double d = (card == null || card.getDiscountPercent() == null) ? 0 : card.getDiscountPercent();
        return totalPrice() * (1 - d / 100.0);
    }
}
