import java.time.LocalDate;

/** Карта пассажира: пассажир как участник отношений с перевозчиком */
public class PassengerCard {
    private String cardNumber;
    private String category;      // например: "Студент", "Пенсионер", "Взрослый"
    private double discountPercent;
    private LocalDate issueDate;
    private Passenger passenger;

    public PassengerCard(String cardNumber, String category, double discountPercent,
                         LocalDate issueDate, Passenger passenger) {
        this.cardNumber = cardNumber;
        this.category = category;
        this.discountPercent = discountPercent;
        this.issueDate = issueDate;
        this.passenger = passenger;
    }

    public String getCardNumber() { return cardNumber; }
    public String getCategory() { return category; }
    public double getDiscountPercent() { return discountPercent; }
    public LocalDate getIssueDate() { return issueDate; }
    public Passenger getPassenger() { return passenger; }

    @Override
    public String toString() {
        return "Карта №" + cardNumber + " [" + category + ", скидка " + discountPercent + "%]";
    }
}
