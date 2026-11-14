/** Билет дальнего следования */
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

    public String getTrainNumber() { return trainNumber; }
    public int getCarNumber() { return carNumber; }
    public int getSeatNumber() { return seatNumber; }

    @Override
    public String getDescription() {
        return "Дальнее след.: поезд " + trainNumber + ", вагон " + carNumber + ", место " + seatNumber;
    }
}
