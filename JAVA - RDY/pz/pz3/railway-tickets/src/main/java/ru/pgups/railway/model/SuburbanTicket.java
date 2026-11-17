package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** Билет на пригородную электричку. */
@Entity
@Table(name = "suburban_tickets")
@Getter
@Setter
@NoArgsConstructor
public class SuburbanTicket extends Ticket {

    @Column(nullable = false)
    private Integer zone;

    @Column(name = "valid_days", nullable = false)
    private Integer validDays;

    public SuburbanTicket(int ticketNumber, double price, int zone, int validDays) {
        super(ticketNumber, price);
        this.zone = zone;
        this.validDays = validDays;
    }

    @Override
    public String getDescription() {
        return "Зона " + zone + ", действует дней: " + validDays;
    }

    @Override
    public String getType() {
        return "suburban";
    }

    @Override
    public String getTypeTitle() {
        return "Пригородный";
    }
}
