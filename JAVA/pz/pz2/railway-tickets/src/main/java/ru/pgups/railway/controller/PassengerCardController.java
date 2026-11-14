package ru.pgups.railway.controller;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/cards")
public class PassengerCardController {

    /** GET /cards — страница со списком (верстка) */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Карты пассажиров");
        model.addAttribute("active", "cards");
        return "cards/list";
    }

    /** GET /cards/new — форма создания */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("title", "Новая карта пассажира");
        model.addAttribute("active", "cards");
        model.addAttribute("editMode", false);
        return "cards/form";
    }

    /** GET /cards/{id}/edit — форма редактирования */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable String id, Model model) {
        model.addAttribute("title", "Редактирование карты пассажира");
        model.addAttribute("active", "cards");
        model.addAttribute("editMode", true);
        model.addAttribute("id", id);
        return "cards/form";
    }
}
