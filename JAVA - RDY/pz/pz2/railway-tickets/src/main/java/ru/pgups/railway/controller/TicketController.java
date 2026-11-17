package ru.pgups.railway.controller;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.util.Map;

/**
 * Билеты: одна форма на три типа билетов (наследники Ticket)
 * Тип передается GET-параметром: long, suburban, baggage
 */
@Controller
@RequestMapping("/tickets")
public class TicketController {

    private static final Map<String, String> TYPES = Map.of(
            "long", "Билет дальнего следования",
            "suburban", "Пригородный билет",
            "baggage", "Багажная квитанция");

    /** GET /tickets — страница со списком (верстка) */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Билеты");
        model.addAttribute("active", "tickets");
        return "tickets/list";
    }

    /** GET /tickets/new?type=long — форма создания билета выбранного типа */
    @GetMapping("/new")
    public String createForm(@RequestParam(defaultValue = "long") String type, Model model) {
        String t = normalize(type);
        fillForm(model, t, false);
        model.addAttribute("title", "Новый билет");
        return "tickets/form";
    }

    /** GET /tickets/{id}/edit?type=suburban — форма редактирования */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable String id,
                           @RequestParam(defaultValue = "long") String type,
                           Model model) {
        String t = normalize(type);
        fillForm(model, t, true);
        model.addAttribute("title", "Редактирование билета");
        model.addAttribute("id", id);
        return "tickets/form";
    }

    private void fillForm(Model model, String type, boolean editMode) {
        model.addAttribute("active", "tickets");
        model.addAttribute("editMode", editMode);
        model.addAttribute("type", type);
        model.addAttribute("typeTitle", TYPES.get(type));
    }

    private String normalize(String type) {
        return TYPES.containsKey(type) ? type : "long";
    }
}
