package ru.pgups.railway.mongo.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

/**
 * Схема A (ссылочная, как в реляционной модели): заказ хранит только cardId,
 * а билеты лежат в коллекции tickets и ссылаются на заказ полем orderId.
 */
@Document("orders")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class OrderDoc {

    @Id
    private Long id;
    private String orderNumber;
    private Long cardId;
}
