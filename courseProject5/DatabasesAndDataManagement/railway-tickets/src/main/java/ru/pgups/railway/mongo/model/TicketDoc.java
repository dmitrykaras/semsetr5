package ru.pgups.railway.mongo.model;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

/**
 * Билет любого вида в ОДНОЙ коллекции tickets. Вместо четырёх таблиц (JOINED в PostgreSQL)
 * вид билета хранится в поле type, а поля, не относящиеся к виду, просто отсутствуют (null).
 * Тот же класс используется как вложенный документ в схеме B (orders_embedded).
 */
@Document("tickets")
@Getter
@Setter
@NoArgsConstructor
public class TicketDoc {

    public static final String LONG = "long";
    public static final String SUBURBAN = "suburban";
    public static final String BAGGAGE = "baggage";

    @Id
    private Long id;
    private Integer ticketNumber;
    private Double price;
    /** null - билет ещё не оформлен в заказ (в схеме B не используется) */
    private Long orderId;
    private String type;

    // билет дальнего следования
    private String trainNumber;
    private Integer carNumber;
    private Integer seatNumber;
    // пригородный
    private Integer zone;
    private Integer validDays;
    // багажная квитанция
    private Double weightKg;

    public static TicketDoc longDistance(Long id, int number, double price,
                                         String train, int car, int seat) {
        TicketDoc t = base(id, number, price, LONG);
        t.trainNumber = train;
        t.carNumber = car;
        t.seatNumber = seat;
        return t;
    }

    public static TicketDoc suburban(Long id, int number, double price, int zone, int validDays) {
        TicketDoc t = base(id, number, price, SUBURBAN);
        t.zone = zone;
        t.validDays = validDays;
        return t;
    }

    public static TicketDoc baggage(Long id, int number, double price, double weightKg) {
        TicketDoc t = base(id, number, price, BAGGAGE);
        t.weightKg = weightKg;
        return t;
    }

    private static TicketDoc base(Long id, int number, double price, String type) {
        TicketDoc t = new TicketDoc();
        t.id = id;
        t.ticketNumber = number;
        t.price = price;
        t.type = type;
        return t;
    }
}
