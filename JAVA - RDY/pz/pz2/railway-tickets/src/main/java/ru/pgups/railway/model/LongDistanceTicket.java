package ru.pgups.railway.model;

import lombok.Getter;

/** Билет дальнего следования */
@Getter
public class LongDistanceTicket extends Ticket {

    private String trainNumber;
    private int carNumber;
    private int seatNumber;

    public LongDistanceTicket(int ticketNumber, double price,
                              String trainNumber, int carNumber, int seatNumber) {
        super(ticketNumber, price);
        this.trainNumber = trainNumber;
        this.carNumber = carNumber;
        this.seatNumber = seatNumber;
    }

    @Override
    public String getDescription() {
        return "Дальнее след.: поезд " + trainNumber + ", вагон " + carNumber + ", место " + seatNumber;
    }
}
