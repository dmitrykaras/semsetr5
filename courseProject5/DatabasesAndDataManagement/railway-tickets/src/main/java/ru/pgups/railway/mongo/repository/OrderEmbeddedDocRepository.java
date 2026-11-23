package ru.pgups.railway.mongo.repository;

import org.springframework.data.mongodb.repository.MongoRepository;
import ru.pgups.railway.mongo.model.OrderEmbeddedDoc;

public interface OrderEmbeddedDocRepository extends MongoRepository<OrderEmbeddedDoc, Long> {
}
