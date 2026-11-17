package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** Багажная квитанция. */
@Entity
@Table(name = "baggage_tickets")
@Getter
@Setter
@NoArgsConstructor
public class BaggageTicket extends Ticket {

    @Column(name = "weight_kg", nullable = false)
    private Double weightKg;

    public BaggageTicket(int ticketNumber, double price, double weightKg) {
        super(ticketNumber, price);
        this.weightKg = weightKg;
    }

    @Override
    public String getDescription() {
        return "Багаж: " + weightKg + " кг";
    }

    @Override
    public String getType() {
        return "baggage";
    }

    @Override
    public String getTypeTitle() {
        return "Багажная квитанция";
    }
}
