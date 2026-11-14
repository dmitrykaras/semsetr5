package ru.pgups.railway.model;

import lombok.Getter;
import lombok.Setter;

/** Базовый класс билета: содержит только номер и цену. Расширяется наследниками. */
@Getter
public abstract class Ticket {

    private final int ticketNumber;

    @Setter
    private double price;

    protected Ticket(int ticketNumber, double price) {
        this.ticketNumber = ticketNumber;
        this.price = price;
    }

    /** Описание специфичных данных билета (реализуют наследники) */
    public abstract String getDescription();

    @Override
    public String toString() {
        return "Билет №" + ticketNumber + " | " + getDescription() + " | " + price + " руб.";
    }
}
