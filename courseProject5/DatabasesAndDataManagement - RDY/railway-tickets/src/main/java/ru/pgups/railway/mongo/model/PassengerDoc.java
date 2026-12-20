package ru.pgups.railway.mongo.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

import java.time.LocalDate;

/** Пассажир (коллекция passengers) */
@Document("passengers")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class PassengerDoc {

    @Id
    private Long id;
    private String fullName;
    private LocalDate birthDate;
    private String passportNumber;
}
