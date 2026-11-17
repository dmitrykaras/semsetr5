package ru.pgups.railway.model;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.Setter;

import java.time.LocalDate;

/** Пассажир как личность */
@Getter
@Setter
@AllArgsConstructor
public class Passenger {

    private String fullName;
    private LocalDate birthDate;
    private String passportNumber;

    @Override
    public String toString() {
        return fullName + " (д.р. " + birthDate + ", паспорт " + passportNumber + ")";
    }
}
