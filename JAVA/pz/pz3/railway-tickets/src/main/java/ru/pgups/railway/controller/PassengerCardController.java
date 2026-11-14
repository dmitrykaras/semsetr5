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
import ru.pgups.railway.model.Passenger;
import ru.pgups.railway.model.PassengerCard;
import ru.pgups.railway.repository.PassengerCardRepository;
import ru.pgups.railway.repository.PassengerRepository;

@Controller
@RequestMapping("/cards")
@RequiredArgsConstructor
public class PassengerCardController {

    private final PassengerCardRepository cards;
    private final PassengerRepository passengers;

    /** GET /cards – список карт. */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Карты пассажиров");
        model.addAttribute("active", "cards");
        model.addAttribute("cards", cards.findAll(Sort.by("cardNumber")));
        return "cards/list";
    }

    /** GET /cards/new – форма создания. */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("card", new PassengerCard());
        model.addAttribute("selectedPassengerId", null);
        return form(model, false);
    }

    /** GET /cards/{id}/edit – форма редактирования. */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable Long id, Model model) {
        PassengerCard card = find(id);
        model.addAttribute("card", card);
        model.addAttribute("selectedPassengerId", card.getPassenger().getId());
        return form(model, true);
    }

    /** POST /cards – добавление. */
    @PostMapping
    public String create(@ModelAttribute("card") PassengerCard card,
                         @RequestParam Long passengerId,
                         Model model, RedirectAttributes ra) {
        card.setId(null);
        card.setPassenger(findPassenger(passengerId));
        try {
            cards.save(card);
        } catch (DataIntegrityViolationException e) {
            model.addAttribute("error", "Карта с таким номером уже существует");
            model.addAttribute("selectedPassengerId", passengerId);
            return form(model, false);
        }
        ra.addFlashAttribute("success", "Карта добавлена");
        return "redirect:/cards";
    }

    /** POST /cards/{id} – сохранение изменений. */
    @PostMapping("/{id}")
    public String update(@PathVariable Long id,
                         @ModelAttribute("card") PassengerCard form,
                         @RequestParam Long passengerId,
                         Model model, RedirectAttributes ra) {
        PassengerCard card = find(id);
        card.setCardNumber(form.getCardNumber());
        card.setCategory(form.getCategory());
        card.setDiscountPercent(form.getDiscountPercent());
        card.setIssueDate(form.getIssueDate());
        card.setPassenger(findPassenger(passengerId));
        try {
            cards.save(card);
        } catch (DataIntegrityViolationException e) {
            form.setId(id);
            model.addAttribute("error", "Карта с таким номером уже существует");
            model.addAttribute("selectedPassengerId", passengerId);
            return form(model, true);
        }
        ra.addFlashAttribute("success", "Изменения сохранены");
        return "redirect:/cards";
    }

    /** POST /cards/{id}/delete – удаление. */
    @PostMapping("/{id}/delete")
    public String delete(@PathVariable Long id, RedirectAttributes ra) {
        try {
            cards.deleteById(id);
            ra.addFlashAttribute("success", "Карта удалена");
        } catch (DataIntegrityViolationException e) {
            ra.addFlashAttribute("error", "Нельзя удалить карту: она используется в заказах");
        }
        return "redirect:/cards";
    }

    private PassengerCard find(Long id) {
        return cards.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    private Passenger findPassenger(Long id) {
        return passengers.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST));
    }

    private String form(Model model, boolean editMode) {
        model.addAttribute("title", editMode ? "Редактирование карты пассажира" : "Новая карта пассажира");
        model.addAttribute("active", "cards");
        model.addAttribute("editMode", editMode);
        model.addAttribute("passengers", passengers.findAll(Sort.by("fullName")));
        return "cards/form";
    }
}
