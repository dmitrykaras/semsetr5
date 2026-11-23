package ru.pgups.railway.mongo.repository;

import org.springframework.data.mongodb.repository.MongoRepository;
import ru.pgups.railway.mongo.model.OrderDoc;

public interface OrderDocRepository extends MongoRepository<OrderDoc, Long> {
}
