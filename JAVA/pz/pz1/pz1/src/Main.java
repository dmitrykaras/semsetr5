import java.time.LocalDate;

public class Main {
    public static void main(String[] args) {
        Passenger p = new Passenger("Иванов Иван Иванович", LocalDate.of(2003, 5, 14), "4510 123456");
        PassengerCard card = new PassengerCard("C-0001", "Студент", 50, LocalDate.of(2024, 9, 1), p);

        Order order = new Order("ORD-2026-001", card);
        order.addTicket(new LongDistanceTicket(1001, 3200.0, "016А", 7, 23));
        order.addTicket(new SuburbanTicket(1002, 150.0, 2, 30));
        order.addTicket(new BaggageTicket(1003, 400.0, 25.5));

        order.print();
    }
}
