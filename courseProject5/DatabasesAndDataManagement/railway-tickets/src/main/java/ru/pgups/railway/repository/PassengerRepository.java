package ru.pgups.railway.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import ru.pgups.railway.model.Passenger;

public interface PassengerRepository extends JpaRepository<Passenger, Long> {
}
