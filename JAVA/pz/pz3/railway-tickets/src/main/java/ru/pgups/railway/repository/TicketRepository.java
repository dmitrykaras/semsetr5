package ru.pgups.railway.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import ru.pgups.railway.model.Ticket;

import java.util.List;

/** Репозиторий для всей иерархии билетов: возвращает объекты нужных подклассов. */
public interface TicketRepository extends JpaRepository<Ticket, Long> {

    /** Билеты, не включённые ни в один заказ. */
    @Query("select t from Ticket t where t.ticketOrder is null order by t.ticketNumber")
    List<Ticket> findFree();

    /** Свободные билеты и билеты указанного заказа (для формы редактирования заказа). */
    @Query("select t from Ticket t where t.ticketOrder is null or t.ticketOrder.id = :orderId order by t.ticketNumber")
    List<Ticket> findFreeOrInOrder(@Param("orderId") Long orderId);
}
