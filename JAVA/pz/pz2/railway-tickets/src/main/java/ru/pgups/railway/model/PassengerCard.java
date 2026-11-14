package ru.pgups.railway.model;

import lombok.AllArgsConstructor;
import lombok.Getter;

import java.time.LocalDate;

/** Карта пассажира: пассажир как участник отношений с перевозчиком */
@Getter
@AllArgsConstructor
public class PassengerCard {

    private String cardNumber;
    private String category; // Студент, пенсионер, взрослый
    private double discountPercent;
    private LocalDate issueDate;
    private Passenger passenger;

    @Override
    public String toString() {
        return "Карта №" + cardNumber + " [" + category + ", скидка " + discountPercent + "%]";
    }
}
