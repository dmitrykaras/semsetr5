package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** Билет дальнего следования. */
@Entity
@Table(name = "long_distance_tickets")
@Getter
@Setter
@NoArgsConstructor
public class LongDistanceTicket extends Ticket {

    @Column(name = "train_number", nullable = false)
    private String trainNumber;

    @Column(name = "car_number", nullable = false)
    private Integer carNumber;

    @Column(name = "seat_number", nullable = false)
    private Integer seatNumber;

    public LongDistanceTicket(int ticketNumber, double price,
                              String trainNumber, int carNumber, int seatNumber) {
        super(ticketNumber, price);
        this.trainNumber = trainNumber;
        this.carNumber = carNumber;
        this.seatNumber = seatNumber;
    }

    @Override
    public String getDescription() {
        return "Поезд " + trainNumber + ", вагон " + carNumber + ", место " + seatNumber;
    }

    @Override
    public String getType() {
        return "long";
    }

    @Override
    public String getTypeTitle() {
        return "Дальнего следования";
    }
}
