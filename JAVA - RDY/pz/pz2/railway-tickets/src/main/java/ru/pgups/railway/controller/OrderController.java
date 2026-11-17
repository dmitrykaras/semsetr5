package ru.pgups.railway.controller;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/orders")
public class OrderController {

    /** GET /orders — страница со списком (верстка) */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Заказы");
        model.addAttribute("active", "orders");
        return "orders/list";
    }

    /** GET /orders/new — форма создания */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("title", "Новый заказ");
        model.addAttribute("active", "orders");
        model.addAttribute("editMode", false);
        return "orders/form";
    }

    /** GET /orders/{id}/edit — форма редактирования */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable String id, Model model) {
        model.addAttribute("title", "Редактирование заказа");
        model.addAttribute("active", "orders");
        model.addAttribute("editMode", true);
        model.addAttribute("id", id);
        return "orders/form";
    }
}
