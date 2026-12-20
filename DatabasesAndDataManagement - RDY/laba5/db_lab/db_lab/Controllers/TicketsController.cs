using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using RailwayBooking.Data;
using RailwayBooking.Helpers;
using RailwayBooking.Models;

namespace RailwayBooking.Controllers;

public class TicketsController : Controller
{
    private readonly ApplicationDbContext _context;

    public TicketsController(ApplicationDbContext context)
    {
        _context = context;
    }

    // GET: Tickets (Просмотр всех билетов)
    [ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
    public async Task<IActionResult> Index()
    {
        var tickets = await _context.Tickets
            .Include(t => t.Trip)
            .Include(t => t.Passenger)
            .AsNoTracking()
            .OrderBy(t => t.ID)
            .ToListAsync();

        return View(tickets);
    }

    // GET: Tickets/Create (Форма добавления билета)
    public async Task<IActionResult> Create()
    {
        var ticket = new Ticket();
        await LoadListsAsync(ticket);
        return View(ticket);
    }

    // POST: Tickets/Create
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Create([Bind("TripID,PassengerID,SeatNumber,Price")] Ticket ticket)
    {
        await ValidateAsync(ticket, null);

        if (ModelState.IsValid)
        {
            ticket.PurchaseTime = DateTime.UtcNow; // timestamptz требует Kind=Utc
            try
            {
                _context.Add(ticket);
                await _context.SaveChangesAsync();
                TempData["Success"] = "Билет оформлен.";
                return RedirectToAction(nameof(Index));
            }
            // Страховка от гонки: сработал UNIQUE (код 23505) на уровне БД
            catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" })
            {
                ModelState.AddModelError(nameof(Ticket.SeatNumber),
                    "Это место только что купил другой пассажир.");
            }
            catch (DbUpdateException ex)
            {
                ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            }
        }

        await LoadListsAsync(ticket);
        return View(ticket);
    }

    // GET: Tickets/Edit/5 (Форма изменения билета)
    public async Task<IActionResult> Edit(int id)
    {
        var ticket = await _context.Tickets.AsNoTracking().FirstOrDefaultAsync(t => t.ID == id);
        if (ticket == null) return NotFound();

        await LoadListsAsync(ticket);
        return View(ticket);
    }

    // POST: Tickets/Edit/5
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id, [Bind("ID,TripID,PassengerID,SeatNumber,Price")] Ticket model)
    {
        if (id != model.ID) return BadRequest();

        await ValidateAsync(model, id);

        if (ModelState.IsValid)
        {
            var ticket = await _context.Tickets.FindAsync(id);
            if (ticket == null) return NotFound();

            // Время покупки не меняется — это факт, зафиксированный при оформлении
            ticket.TripID = model.TripID;
            ticket.PassengerID = model.PassengerID;
            ticket.SeatNumber = model.SeatNumber;
            ticket.Price = model.Price;

            try
            {
                await _context.SaveChangesAsync();
                TempData["Success"] = "Билет изменён.";
                return RedirectToAction(nameof(Index));
            }
            catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" })
            {
                ModelState.AddModelError(nameof(Ticket.SeatNumber), "Это место на выбранном рейсе уже занято.");
            }
            catch (DbUpdateException ex)
            {
                ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            }
        }

        await LoadListsAsync(model);
        return View(model);
    }

    // POST: Tickets/Delete/5 (Удаление билета)
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Delete(int id)
    {
        var ticket = await _context.Tickets.FindAsync(id);
        if (ticket != null)
        {
            _context.Tickets.Remove(ticket);
            await _context.SaveChangesAsync();
            TempData["Success"] = "Билет удалён.";
        }
        return RedirectToAction(nameof(Index));
    }

    // Общая проверка для Create/Edit. excludeId — билет, который редактируется (его место не считается занятым)
    private async Task ValidateAsync(Ticket ticket, int? excludeId)
    {
        if (ticket.Price <= 0)
            ModelState.AddModelError(nameof(Ticket.Price), "Цена должна быть больше нуля.");

        if (ticket.SeatNumber <= 0)
            ModelState.AddModelError(nameof(Ticket.SeatNumber), "Номер места должен быть больше нуля.");

        // Проверка заранее: место на этом рейсе уже продано?
        if (await _context.Tickets.AnyAsync(t =>
                t.ID != excludeId &&
                t.TripID == ticket.TripID && t.SeatNumber == ticket.SeatNumber))
            ModelState.AddModelError(nameof(Ticket.SeatNumber),
                "Это место на выбранном рейсе уже занято.");
    }

    private async Task LoadListsAsync(Ticket ticket)
    {
        var trips = await _context.Trips
            .Include(t => t.DepartureStation)
            .Include(t => t.ArrivalStation)
            .AsNoTracking()
            .OrderBy(t => t.DepartureTime)
            .ToListAsync();

        var tripItems = trips.Select(t => new
        {
            t.ID,
            Text = $"{t.TrainNumber}: {t.DepartureStation?.Name} → {t.ArrivalStation?.Name}, {t.DepartureTime:dd.MM.yyyy HH:mm}"
        });

        ViewBag.Trips = new SelectList(tripItems, "ID", "Text", ticket.TripID);
        ViewBag.Passengers = new SelectList(
            _context.Passengers.AsNoTracking().OrderBy(p => p.FullName), "ID", "FullName", ticket.PassengerID);
    }
}
