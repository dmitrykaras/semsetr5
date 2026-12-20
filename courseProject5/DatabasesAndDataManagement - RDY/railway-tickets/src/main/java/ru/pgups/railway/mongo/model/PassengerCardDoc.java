package ru.pgups.railway.mongo.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

import java.time.LocalDate;

/** Карта пассажира (коллекция passenger_cards); на пассажира ссылается по passengerId */
@Document("passenger_cards")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class PassengerCardDoc {

    @Id
    private Long id;
    private String cardNumber;
    private String category;
    private Double discountPercent;
    private LocalDate issueDate;
    private Long passengerId;
}
