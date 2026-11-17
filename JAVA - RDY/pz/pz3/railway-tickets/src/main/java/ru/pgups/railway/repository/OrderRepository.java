package ru.pgups.railway.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import ru.pgups.railway.model.Order;

public interface OrderRepository extends JpaRepository<Order, Long> {
}
