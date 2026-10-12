using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using RailwayBooking.Data;
using RailwayBooking.Helpers;
using RailwayBooking.Models;

namespace RailwayBooking.Controllers;

public class PassengersController : Controller
{
    private readonly ApplicationDbContext _context;

    public PassengersController(ApplicationDbContext context) => _context = context;

    // GET: Passengers
    public async Task<IActionResult> Index()
    {
        var passengers = await _context.Passengers.AsNoTracking().OrderBy(p => p.ID).ToListAsync();
        return View(passengers);
    }

    // GET: Passengers/Create
    public IActionResult Create() => View(new Passenger());

    // POST: Passengers/Create
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Create([Bind("FullName,PassportData,Email")] Passenger passenger)
    {
        if (!ModelState.IsValid) return View(passenger);

        try
        {
            _context.Add(passenger);
            await _context.SaveChangesAsync();
            TempData["Success"] = "Пассажир добавлен.";
            return RedirectToAction(nameof(Index));
        }
        catch (DbUpdateException ex)
        {
            ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            return View(passenger);
        }
    }

    // GET: Passengers/Edit/5
    public async Task<IActionResult> Edit(int id)
    {
        var passenger = await _context.Passengers.AsNoTracking().FirstOrDefaultAsync(p => p.ID == id);
        return passenger == null ? NotFound() : View(passenger);
    }

    // POST: Passengers/Edit/5
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id, [Bind("ID,FullName,PassportData,Email")] Passenger model)
    {
        if (id != model.ID) return BadRequest();
        if (!ModelState.IsValid) return View(model);

        var passenger = await _context.Passengers.FindAsync(id);
        if (passenger == null) return NotFound();

        passenger.FullName = model.FullName;
        passenger.PassportData = model.PassportData;
        passenger.Email = model.Email;

        try
        {
            await _context.SaveChangesAsync();
            TempData["Success"] = "Данные пассажира изменены.";
            return RedirectToAction(nameof(Index));
        }
        catch (DbUpdateException ex)
        {
            ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            return View(model);
        }
    }

    // POST: Passengers/Delete/5 (билеты пассажира удаляются каскадом)
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Delete(int id)
    {
        var passenger = await _context.Passengers.FindAsync(id);
        if (passenger != null)
        {
            try
            {
                _context.Passengers.Remove(passenger);
                await _context.SaveChangesAsync();
                TempData["Success"] = "Пассажир удалён вместе с его билетами.";
            }
            catch (DbUpdateException ex)
            {
                TempData["Error"] = DbErrors.Describe(ex);
            }
        }
        return RedirectToAction(nameof(Index));
    }
}
