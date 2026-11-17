package ru.pgups.railway.model;

import lombok.Getter;

/** Багажная квитанция */
@Getter
public class BaggageTicket extends Ticket {

    private double weightKg;

    public BaggageTicket(int ticketNumber, double price, double weightKg) {
        super(ticketNumber, price);
        this.weightKg = weightKg;
    }

    @Override
    public String getDescription() {
        return "Багаж: " + weightKg + " кг";
    }
}
