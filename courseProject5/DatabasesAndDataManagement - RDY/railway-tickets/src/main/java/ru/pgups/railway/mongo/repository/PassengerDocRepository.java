package ru.pgups.railway.mongo.repository;

import org.springframework.data.mongodb.repository.MongoRepository;
import ru.pgups.railway.mongo.model.PassengerDoc;

public interface PassengerDocRepository extends MongoRepository<PassengerDoc, Long> {
}
