package ru.pgups.railway.mongo.repository;

import org.springframework.data.mongodb.repository.MongoRepository;
import ru.pgups.railway.mongo.model.PassengerCardDoc;

public interface PassengerCardDocRepository extends MongoRepository<PassengerCardDoc, Long> {
}
