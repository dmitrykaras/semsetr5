package ru.pgups.railway.controller;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/passengers")
public class PassengerController {

    /** GET /passengers — страница со списком (верстка) */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Пассажиры");
        model.addAttribute("active", "passengers");
        return "passengers/list";
    }

    /** GET /passengers/new — форма создания */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("title", "Новый пассажир");
        model.addAttribute("active", "passengers");
        model.addAttribute("editMode", false);
        return "passengers/form";
    }

    /** GET /passengers/{id}/edit — форма редактирования */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable String id, Model model) {
        model.addAttribute("title", "Редактирование пассажира");
        model.addAttribute("active", "passengers");
        model.addAttribute("editMode", true);
        model.addAttribute("id", id);
        return "passengers/form";
    }
}
