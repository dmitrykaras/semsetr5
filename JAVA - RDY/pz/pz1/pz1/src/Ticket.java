public abstract class Ticket {
    private final int ticketNumber;
    private double price;

    protected Ticket(int ticketNumber, double price) {
        this.ticketNumber = ticketNumber;
        this.price = price;
    }

    public int getTicketNumber() { return ticketNumber; }
    public double getPrice() { return price; }
    public void setPrice(double price) { this.price = price; }

    /** Описание специфичных данных билета (реализуют наследники) */
    public abstract String getDescription();

    @Override
    public String toString() {
        return "Билет №" + ticketNumber + " | " + getDescription() + " | " + price + " руб.";
    }
}
