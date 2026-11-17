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
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import ru.pgups.railway.model.Passenger;
import ru.pgups.railway.repository.PassengerRepository;

@Controller
@RequestMapping("/passengers")
@RequiredArgsConstructor
public class PassengerController {

    private final PassengerRepository passengers;

    /** GET /passengers – список пассажиров. */
    @GetMapping
    public String list(Model model) {
        model.addAttribute("title", "Пассажиры");
        model.addAttribute("active", "passengers");
        model.addAttribute("passengers", passengers.findAll(Sort.by("fullName")));
        return "passengers/list";
    }

    /** GET /passengers/new – форма создания. */
    @GetMapping("/new")
    public String createForm(Model model) {
        model.addAttribute("passenger", new Passenger());
        return form(model, false);
    }

    /** GET /passengers/{id}/edit – форма редактирования. */
    @GetMapping("/{id}/edit")
    public String editForm(@PathVariable Long id, Model model) {
        model.addAttribute("passenger", find(id));
        return form(model, true);
    }

    /** POST /passengers – добавление. */
    @PostMapping
    public String create(@ModelAttribute("passenger") Passenger passenger,
                         Model model, RedirectAttributes ra) {
        passenger.setId(null);
        try {
            passengers.save(passenger);
        } catch (DataIntegrityViolationException e) {
            model.addAttribute("error", "Пассажир с таким номером паспорта уже существует");
            return form(model, false);
        }
        ra.addFlashAttribute("success", "Пассажир добавлен");
        return "redirect:/passengers";
    }

    /** POST /passengers/{id} – сохранение изменений. */
    @PostMapping("/{id}")
    public String update(@PathVariable Long id,
                         @ModelAttribute("passenger") Passenger form,
                         Model model, RedirectAttributes ra) {
        Passenger passenger = find(id);
        passenger.setFullName(form.getFullName());
        passenger.setBirthDate(form.getBirthDate());
        passenger.setPassportNumber(form.getPassportNumber());
        try {
            passengers.save(passenger);
        } catch (DataIntegrityViolationException e) {
            form.setId(id);
            model.addAttribute("error", "Пассажир с таким номером паспорта уже существует");
            return form(model, true);
        }
        ra.addFlashAttribute("success", "Изменения сохранены");
        return "redirect:/passengers";
    }

    /** POST /passengers/{id}/delete – удаление. */
    @PostMapping("/{id}/delete")
    public String delete(@PathVariable Long id, RedirectAttributes ra) {
        try {
            passengers.deleteById(id);
            ra.addFlashAttribute("success", "Пассажир удалён");
        } catch (DataIntegrityViolationException e) {
            ra.addFlashAttribute("error", "Нельзя удалить пассажира: на него оформлены карты");
        }
        return "redirect:/passengers";
    }

    private Passenger find(Long id) {
        return passengers.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    private String form(Model model, boolean editMode) {
        model.addAttribute("title", editMode ? "Редактирование пассажира" : "Новый пассажир");
        model.addAttribute("active", "passengers");
        model.addAttribute("editMode", editMode);
        return "passengers/form";
    }
}
