package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.format.annotation.DateTimeFormat;

import java.time.LocalDate;

/** Карта пассажира: пассажир как участник отношений с перевозчиком. */
@Entity
@Table(name = "passenger_cards")
@Getter
@Setter
@NoArgsConstructor
public class PassengerCard {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "card_number", nullable = false, unique = true)
    private String cardNumber;

    /** Например: "Студент", "Пенсионер", "Взрослый". */
    @Column(nullable = false)
    private String category;

    @Column(name = "discount_percent", nullable = false)
    private Double discountPercent;

    @DateTimeFormat(iso = DateTimeFormat.ISO.DATE)
    @Column(name = "issue_date", nullable = false)
    private LocalDate issueDate;

    @ManyToOne(optional = false)
    @JoinColumn(name = "passenger_id")
    private Passenger passenger;

    public PassengerCard(String cardNumber, String category, double discountPercent,
                         LocalDate issueDate, Passenger passenger) {
        this.cardNumber = cardNumber;
        this.category = category;
        this.discountPercent = discountPercent;
        this.issueDate = issueDate;
        this.passenger = passenger;
    }

    @Override
    public String toString() {
        return "Карта №" + cardNumber + " [" + category + ", скидка " + discountPercent + "%]";
    }
}
