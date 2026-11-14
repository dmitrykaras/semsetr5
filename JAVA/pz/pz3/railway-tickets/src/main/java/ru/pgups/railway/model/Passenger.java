package ru.pgups.railway.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.format.annotation.DateTimeFormat;

import java.time.LocalDate;

/** Пассажир как личность. */
@Entity
@Table(name = "passengers")
@Getter
@Setter
@NoArgsConstructor
public class Passenger {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "full_name", nullable = false)
    private String fullName;

    @DateTimeFormat(iso = DateTimeFormat.ISO.DATE)
    @Column(name = "birth_date", nullable = false)
    private LocalDate birthDate;

    @Column(name = "passport_number", nullable = false, unique = true)
    private String passportNumber;

    public Passenger(String fullName, LocalDate birthDate, String passportNumber) {
        this.fullName = fullName;
        this.birthDate = birthDate;
        this.passportNumber = passportNumber;
    }

    @Override
    public String toString() {
        return fullName + " (д.р. " + birthDate + ", паспорт " + passportNumber + ")";
    }
}
