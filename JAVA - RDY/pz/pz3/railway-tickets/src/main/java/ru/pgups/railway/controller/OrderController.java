package ru.pgups.railway.controller;

import lombok.RequiredArgsConstructor;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import ru.pgups.railway.model.Order;
import ru.pgups.railway.model.Ticket;
import ru.pgups.railway.repository.OrderRepository;
import ru.pgups.railway.repository.PassengerCardRepository;
import ru.pgups.railway.repository.TicketRepository;
import ru.pgups.railway.service.OrderService;

import java.util.List;

@Controller
@RequestMapping("/orders")
@RequiredArgsConstructor
public class OrderController {

    private static final String DUPLICATE = "Заказ с таким номером уже существует";

    private final OrderRepository orders;
    private final PassengerCardRepository cards;
    private final TicketRepository tickets;
    private final OrderService orderService;

    /** GET /orders – список заказов. */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Заказы");
        model.addAttribute("active", "orders");
        model.addAttribute("orders", orders.findAll(Sort.by("orderNumber")));
        return "orders/list";
    }

    /** GET /orders/new – форма создания. */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("order", new Order());
        return form(model, false, null, null, List.of(), tickets.findFree());
    }

    /** GET /orders/{id}/edit – форма редактирования. */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable Long id, Model model) {
        Order order = find(id);
        List<Long> selected = order.getTickets().stream().map(Ticket::getId).toList();
        model.addAttribute("order", order);
        return form(model, true, id, order.getCard().getId(), selected, tickets.findFreeOrInOrder(id));
    }

    /** POST /orders – добавление. */
    @PostMapping
    public String create(@ModelAttribute("order") Order form,
                         @RequestParam Long cardId,
                         @RequestParam(required = false) List<Long> ticketIds,
                         Model model, RedirectAttributes ra) {
        try {
            orderService.save(null, form.getOrderNumber(), cardId, ticketIds);
        } catch (DataIntegrityViolationException e) {
            model.addAttribute("error", DUPLICATE);
            return form(model, false, null, cardId, idsOrEmpty(ticketIds), tickets.findFree());
        }
        ra.addFlashAttribute("success", "Заказ добавлен");
        return "redirect:/orders";
    }

    /** POST /orders/{id} – сохранение изменений. */
    @PostMapping("/{id}")
    public String update(@PathVariable Long id,
                         @ModelAttribute("order") Order form,
                         @RequestParam Long cardId,
                         @RequestParam(required = false) List<Long> ticketIds,
                         Model model, RedirectAttributes ra) {
        find(id);
        try {
            orderService.save(id, form.getOrderNumber(), cardId, ticketIds);
        } catch (DataIntegrityViolationException e) {
            form.setId(id);
            model.addAttribute("error", DUPLICATE);
            return form(model, true, id, cardId, idsOrEmpty(ticketIds), tickets.findFreeOrInOrder(id));
        }
        ra.addFlashAttribute("success", "Изменения сохранены");
        return "redirect:/orders";
    }

    /** POST /orders/{id}/delete – удаление. */
    @PostMapping("/{id}/delete")
    public String delete(@PathVariable Long id, RedirectAttributes ra) {
        orderService.delete(id);
        ra.addFlashAttribute("success", "Заказ удалён, его билеты освобождены");
        return "redirect:/orders";
    }

    private Order find(Long id) {
        return orders.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    private List<Long> idsOrEmpty(List<Long> ids) {
        return ids == null ? List.of() : ids;
    }

    private String form(Model model, boolean editMode, Long id, Long selectedCardId,
                        List<Long> selectedTicketIds, List<Ticket> availableTickets) {
        model.addAttribute("title", editMode ? "Редактирование заказа" : "Новый заказ");
        model.addAttribute("active", "orders");
        model.addAttribute("editMode", editMode);
        model.addAttribute("cards", cards.findAll(Sort.by("cardNumber")));
        model.addAttribute("selectedCardId", selectedCardId);
        model.addAttribute("selectedTicketIds", selectedTicketIds);
        model.addAttribute("availableTickets", availableTickets);
        return "orders/form";
    }
}
