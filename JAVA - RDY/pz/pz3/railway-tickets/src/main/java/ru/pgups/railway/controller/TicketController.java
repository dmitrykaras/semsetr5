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
import ru.pgups.railway.model.BaggageTicket;
import ru.pgups.railway.model.LongDistanceTicket;
import ru.pgups.railway.model.SuburbanTicket;
import ru.pgups.railway.model.Ticket;
import ru.pgups.railway.repository.TicketRepository;

/**
 * Билеты: одна форма на три типа (наследники Ticket). Тип при создании передаётся
 * GET-параметром type (long | suburban | baggage), при редактировании определяется по самому билету.
 * Для каждого типа есть свой POST-обработчик, чтобы Spring связал поля формы с нужным классом.
 */
@Controller
@RequestMapping("/tickets")
@RequiredArgsConstructor
public class TicketController {

    private static final String DUPLICATE = "Билет с таким номером уже существует";

    private final TicketRepository tickets;

    /** GET /tickets – список билетов. */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Билеты");
        model.addAttribute("active", "tickets");
        model.addAttribute("tickets", tickets.findAll(Sort.by("ticketNumber")));
        return "tickets/list";
    }

    /** GET /tickets/new?type=long – форма создания билета выбранного типа. */
    @GetMapping("/new")
    public String createForm(@RequestParam(defaultValue = "long") String type, Model model) {
        Ticket ticket = switch (type) {
            case "suburban" -> new SuburbanTicket();
            case "baggage" -> new BaggageTicket();
            default -> new LongDistanceTicket();
        };
        model.addAttribute("ticket", ticket);
        return form(model, ticket, false);
    }

    /** GET /tickets/{id}/edit – форма редактирования (тип определяется по билету). */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable Long id, Model model) {
        Ticket ticket = find(id);
        model.addAttribute("ticket", ticket);
        return form(model, ticket, true);
    }

    // ---------- добавление ----------

    @PostMapping("/long")
    public String createLong(@ModelAttribute("ticket") LongDistanceTicket ticket, Model model, RedirectAttributes ra) {
        return create(ticket, model, ra);
    }

    @PostMapping("/suburban")
    public String createSuburban(@ModelAttribute("ticket") SuburbanTicket ticket, Model model, RedirectAttributes ra) {
        return create(ticket, model, ra);
    }

    @PostMapping("/baggage")
    public String createBaggage(@ModelAttribute("ticket") BaggageTicket ticket, Model model, RedirectAttributes ra) {
        return create(ticket, model, ra);
    }

    // ---------- редактирование ----------

    @PostMapping("/long/{id}")
    public String updateLong(@PathVariable Long id, @ModelAttribute("ticket") LongDistanceTicket ticket,
                             Model model, RedirectAttributes ra) {
        return update(id, ticket, model, ra);
    }

    @PostMapping("/suburban/{id}")
    public String updateSuburban(@PathVariable Long id, @ModelAttribute("ticket") SuburbanTicket ticket,
                                 Model model, RedirectAttributes ra) {
        return update(id, ticket, model, ra);
    }

    @PostMapping("/baggage/{id}")
    public String updateBaggage(@PathVariable Long id, @ModelAttribute("ticket") BaggageTicket ticket,
                                Model model, RedirectAttributes ra) {
        return update(id, ticket, model, ra);
    }

    // ---------- удаление ----------

    /** POST /tickets/{id}/delete – удаление билета любого типа. */
    @PostMapping("/{id}/delete")
    public String delete(@PathVariable Long id, RedirectAttributes ra) {
        tickets.deleteById(id);
        ra.addFlashAttribute("success", "Билет удалён");
        return "redirect:/tickets";
    }

    // ---------- общая логика ----------

    private String create(Ticket ticket, Model model, RedirectAttributes ra) {
        ticket.setId(null);
        ticket.setTicketOrder(null);
        try {
            tickets.save(ticket);
        } catch (DataIntegrityViolationException e) {
            model.addAttribute("error", DUPLICATE);
            return form(model, ticket, false);
        }
        ra.addFlashAttribute("success", "Билет добавлен");
        return "redirect:/tickets";
    }

    private String update(Long id, Ticket ticket, Model model, RedirectAttributes ra) {
        Ticket existing = find(id);
        if (!existing.getType().equals(ticket.getType())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Нельзя изменить тип билета");
        }
        // id и заказ в форме не передаются – сохраняем прежние значения
        ticket.setId(id);
        ticket.setTicketOrder(existing.getTicketOrder());
        try {
            tickets.save(ticket);
        } catch (DataIntegrityViolationException e) {
            model.addAttribute("error", DUPLICATE);
            return form(model, ticket, true);
        }
        ra.addFlashAttribute("success", "Изменения сохранены");
        return "redirect:/tickets";
    }

    private Ticket find(Long id) {
        return tickets.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    private String form(Model model, Ticket ticket, boolean editMode) {
        model.addAttribute("title", editMode ? "Редактирование билета" : "Новый билет");
        model.addAttribute("active", "tickets");
        model.addAttribute("editMode", editMode);
        model.addAttribute("type", ticket.getType());
        model.addAttribute("typeTitle", ticket.getTypeTitle());
        return "tickets/form";
    }
}
