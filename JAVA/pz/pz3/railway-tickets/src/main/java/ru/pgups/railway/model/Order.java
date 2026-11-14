package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.ArrayList;
import java.util.List;

/** Заказ: номер, карта пассажира и список билетов. */
@Entity
@Table(name = "orders")
@Getter
@Setter
@NoArgsConstructor
public class Order {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "order_number", nullable = false, unique = true)
    private String orderNumber;

    @ManyToOne(optional = false)
    @JoinColumn(name = "card_id")
    private PassengerCard card;

    /** Обратная сторона связи: внешний ключ order_id хранится в таблице билетов. */
    @OneToMany(mappedBy = "ticketOrder")
    private List<Ticket> tickets = new ArrayList<>();

    public Order(String orderNumber, PassengerCard card) {
        this.orderNumber = orderNumber;
        this.card = card;
    }

    public void addTicket(Ticket ticket) {
        ticket.setTicketOrder(this);
        tickets.add(ticket);
    }

    public boolean removeTicket(Ticket ticket) {
        ticket.setTicketOrder(null);
        return tickets.remove(ticket);
    }

    public double getTotalPrice() {
        double sum = 0;
        for (Ticket t : tickets) sum += t.getPrice();
        return sum;
    }

    public double getTotalWithDiscount() {
        double discount = (card == null || card.getDiscountPercent() == null) ? 0 : card.getDiscountPercent();
        return getTotalPrice() * (1 - discount / 100.0);
    }
}
