package ru.pgups.railway.mongo.repository;

import org.springframework.data.mongodb.repository.MongoRepository;
import ru.pgups.railway.mongo.model.TicketDoc;

import java.util.List;

public interface TicketDocRepository extends MongoRepository<TicketDoc, Long> {

    List<TicketDoc> findByOrderId(Long orderId);

    List<TicketDoc> findByTrainNumber(String trainNumber);
}
