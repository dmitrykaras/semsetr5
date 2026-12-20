package ru.pgups.railway.mongo.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** Копия нужных полей карты внутри заказа (денормализация в схеме B) */
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class CardSnapshot {

    private Long cardId;
    private String cardNumber;
    private String category;
    private Double discountPercent;
}
