using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using RailwayBooking.Data;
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
            .ToListAsync();

        return View(tickets);
    }

    // GET: Tickets/Create (Форма добавления билета)
    public IActionResult Create()
    {
        ViewBag.Trips = new SelectList(_context.Trips, "ID", "TrainNumber");
        ViewBag.Passengers = new SelectList(_context.Passengers, "ID", "FullName");
        return View();
    }

    // POST: Tickets/Create
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(Ticket ticket)
    {
        if (ticket.Price <= 0)
            ModelState.AddModelError(nameof(Ticket.Price), "Цена должна быть больше нуля.");

        // Проверка заранее: место на этом рейсе уже продано?
        if (await _context.Tickets.AnyAsync(t =>
                t.TripID == ticket.TripID && t.SeatNumber == ticket.SeatNumber))
            ModelState.AddModelError(nameof(Ticket.SeatNumber),
                "Это место на выбранном рейсе уже занято.");

        if (ModelState.IsValid)
        {
            ticket.PurchaseTime = DateTime.UtcNow; // timestamptz требует Kind=Utc
            try
            {
                _context.Add(ticket);
                await _context.SaveChangesAsync();
                return RedirectToAction(nameof(Index));
            }
            // Страховка от гонки: сработал UNIQUE (код 23505) на уровне БД
            catch (DbUpdateException ex) when (ex.InnerException is PostgresException { SqlState: "23505" })
            {
                ModelState.AddModelError(nameof(Ticket.SeatNumber),
                    "Это место только что купил другой пассажир.");
            }
        }

        ViewBag.Trips = new SelectList(_context.Trips, "ID", "TrainNumber", ticket.TripID);
        ViewBag.Passengers = new SelectList(_context.Passengers, "ID", "FullName", ticket.PassengerID);
        return View(ticket);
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
        }
        return RedirectToAction(nameof(Index));
    }
}