package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Inheritance;
import jakarta.persistence.InheritanceType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/**
 * Базовый класс билета. Иерархия отображается стратегией JOINED:
 * общие поля хранятся в таблице tickets, поля наследников – в своих таблицах.
 */
@Entity
@Table(name = "tickets")
@Inheritance(strategy = InheritanceType.JOINED)
@Getter
@Setter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public abstract class Ticket {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "ticket_number", nullable = false, unique = true)
    private Integer ticketNumber;

    @Column(nullable = false)
    private Double price;

    /** Заказ, в который входит билет (null – билет ещё не оформлен в заказ). */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "order_id")
    private Order ticketOrder;

    protected Ticket(int ticketNumber, double price) {
        this.ticketNumber = ticketNumber;
        this.price = price;
    }

    /** Описание специфичных данных билета (реализуют наследники). */
    public abstract String getDescription();

    /** Код типа билета: long, suburban или baggage. */
    public abstract String getType();

    /** Название типа билета для отображения. */
    public abstract String getTypeTitle();

    @Override
    public String toString() {
        return "Билет №" + ticketNumber + " | " + getDescription() + " | " + price + " руб.";
    }
}
