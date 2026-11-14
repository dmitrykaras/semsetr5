import java.util.ArrayList;
import java.util.List;

/** Заказ: номер и список билетов (экземпляров наследников Ticket) */
public class Order {
    private String orderNumber;
    private PassengerCard card;
    private final List<Ticket> tickets = new ArrayList<>();

    public Order(String orderNumber, PassengerCard card) {
        this.orderNumber = orderNumber;
        this.card = card;
    }

    public void addTicket(Ticket ticket) { tickets.add(ticket); }
    public boolean removeTicket(Ticket ticket) { return tickets.remove(ticket); }
    public List<Ticket> getTickets() { return tickets; }
    public String getOrderNumber() { return orderNumber; }
    public PassengerCard getCard() { return card; }

    public double getTotalPrice() {
        double sum = 0;
        for (Ticket t : tickets) sum += t.getPrice();
        return sum;
    }

    public double getTotalWithDiscount() {
        return getTotalPrice() * (1 - card.getDiscountPercent() / 100.0);
    }

    public void print() {
        System.out.println("Заказ №" + orderNumber);
        System.out.println("Пассажир: " + card.getPassenger());
        System.out.println(card);
        for (Ticket t : tickets) System.out.println("  " + t);
        System.out.printf("Итого: %.2f руб., со скидкой: %.2f руб.%n",
                getTotalPrice(), getTotalWithDiscount());
    }
}
