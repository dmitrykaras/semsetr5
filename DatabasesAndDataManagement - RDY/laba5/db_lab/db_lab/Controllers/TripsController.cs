using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.EntityFrameworkCore;
using RailwayBooking.Data;
using RailwayBooking.Helpers;
using RailwayBooking.Models;

namespace RailwayBooking.Controllers;

public class TripsController : Controller
{
    private readonly ApplicationDbContext _context;

    public TripsController(ApplicationDbContext context) => _context = context;

    // GET: Trips
    public async Task<IActionResult> Index()
    {
        var trips = await _context.Trips
            .Include(t => t.DepartureStation)
            .Include(t => t.ArrivalStation)
            .Include(t => t.Tickets)
            .AsNoTracking()
            .OrderBy(t => t.DepartureTime)
            .ToListAsync();
        return View(trips);
    }

    // GET: Trips/Create
    public async Task<IActionResult> Create()
    {
        var start = DateTime.UtcNow.Date.AddDays(1).AddHours(8);
        var trip = new Trip { DepartureTime = start, ArrivalTime = start.AddHours(4) };
        await LoadStationsAsync(trip);
        return View(trip);
    }

    // POST: Trips/Create
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(
        [Bind("TrainNumber,DepartureStationID,ArrivalStationID,DepartureTime,ArrivalTime")] Trip trip)
    {
        Normalize(trip);
        Validate(trip);

        if (ModelState.IsValid)
        {
            try
            {
                _context.Add(trip);
                await _context.SaveChangesAsync();
                TempData["Success"] = "Рейс добавлен.";
                return RedirectToAction(nameof(Index));
            }
            catch (DbUpdateException ex)
            {
                ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            }
        }

        await LoadStationsAsync(trip);
        return View(trip);
    }

    // GET: Trips/Edit/5
    public async Task<IActionResult> Edit(int id)
    {
        var trip = await _context.Trips.AsNoTracking().FirstOrDefaultAsync(t => t.ID == id);
        if (trip == null) return NotFound();

        await LoadStationsAsync(trip);
        return View(trip);
    }

    // POST: Trips/Edit/5
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id,
        [Bind("ID,TrainNumber,DepartureStationID,ArrivalStationID,DepartureTime,ArrivalTime")] Trip model)
    {
        if (id != model.ID) return BadRequest();

        Normalize(model);
        Validate(model);

        if (ModelState.IsValid)
        {
            var trip = await _context.Trips.FindAsync(id);
            if (trip == null) return NotFound();

            trip.TrainNumber = model.TrainNumber;
            trip.DepartureStationID = model.DepartureStationID;
            trip.ArrivalStationID = model.ArrivalStationID;
            trip.DepartureTime = model.DepartureTime;
            trip.ArrivalTime = model.ArrivalTime;

            try
            {
                await _context.SaveChangesAsync();
                TempData["Success"] = "Рейс изменён.";
                return RedirectToAction(nameof(Index));
            }
            catch (DbUpdateException ex)
            {
                ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            }
        }

        await LoadStationsAsync(model);
        return View(model);
    }

    // POST: Trips/Delete/5 (билеты на рейс удаляются каскадом)
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Delete(int id)
    {
        var trip = await _context.Trips.FindAsync(id);
        if (trip != null)
        {
            try
            {
                _context.Trips.Remove(trip);
                await _context.SaveChangesAsync();
                TempData["Success"] = "Рейс удалён вместе с проданными билетами.";
            }
            catch (DbUpdateException ex)
            {
                TempData["Error"] = DbErrors.Describe(ex);
            }
        }
        return RedirectToAction(nameof(Index));
    }

    // timestamptz в Npgsql принимает только DateTime с Kind=Utc
    private static void Normalize(Trip trip)
    {
        trip.DepartureTime = DateTime.SpecifyKind(trip.DepartureTime, DateTimeKind.Utc);
        trip.ArrivalTime = DateTime.SpecifyKind(trip.ArrivalTime, DateTimeKind.Utc);
    }

    private void Validate(Trip trip)
    {
        if (trip.ArrivalTime <= trip.DepartureTime)
            ModelState.AddModelError(nameof(Trip.ArrivalTime), "Время прибытия должно быть позже времени отправления.");

        if (trip.DepartureStationID == trip.ArrivalStationID)
            ModelState.AddModelError(nameof(Trip.ArrivalStationID), "Станции отправления и прибытия должны различаться.");
    }

    private async Task LoadStationsAsync(Trip trip)
    {
        var stations = await _context.Stations
            .AsNoTracking()
            .OrderBy(s => s.City).ThenBy(s => s.Name)
            .Select(s => new { s.ID, Text = s.Name + " (" + s.City + ")" })
            .ToListAsync();

        ViewBag.DepartureStations = new SelectList(stations, "ID", "Text", trip.DepartureStationID);
        ViewBag.ArrivalStations = new SelectList(stations, "ID", "Text", trip.ArrivalStationID);
    }
}
