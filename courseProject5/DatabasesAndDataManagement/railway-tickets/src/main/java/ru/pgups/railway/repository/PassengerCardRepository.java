package ru.pgups.railway.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import ru.pgups.railway.model.PassengerCard;

public interface PassengerCardRepository extends JpaRepository<PassengerCard, Long> {
}
