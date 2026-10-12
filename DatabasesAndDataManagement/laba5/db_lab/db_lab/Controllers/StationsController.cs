using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using RailwayBooking.Data;
using RailwayBooking.Helpers;
using RailwayBooking.Models;

namespace RailwayBooking.Controllers;

public class StationsController : Controller
{
    private readonly ApplicationDbContext _context;

    public StationsController(ApplicationDbContext context) => _context = context;

    // GET: Stations
    public async Task<IActionResult> Index()
    {
        var stations = await _context.Stations.AsNoTracking().OrderBy(s => s.ID).ToListAsync();
        return View(stations);
    }

    // GET: Stations/Create
    public IActionResult Create() => View(new Station());

    // POST: Stations/Create
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Create([Bind("Name,City")] Station station)
    {
        if (!ModelState.IsValid) return View(station);

        try
        {
            _context.Add(station);
            await _context.SaveChangesAsync();
            TempData["Success"] = "Станция добавлена.";
            return RedirectToAction(nameof(Index));
        }
        catch (DbUpdateException ex)
        {
            ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            return View(station);
        }
    }

    // GET: Stations/Edit/5
    public async Task<IActionResult> Edit(int id)
    {
        var station = await _context.Stations.AsNoTracking().FirstOrDefaultAsync(s => s.ID == id);
        return station == null ? NotFound() : View(station);
    }

    // POST: Stations/Edit/5
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id, [Bind("ID,Name,City")] Station model)
    {
        if (id != model.ID) return BadRequest();
        if (!ModelState.IsValid) return View(model);

        var station = await _context.Stations.FindAsync(id);
        if (station == null) return NotFound();

        station.Name = model.Name;
        station.City = model.City;

        try
        {
            await _context.SaveChangesAsync();
            TempData["Success"] = "Станция изменена.";
            return RedirectToAction(nameof(Index));
        }
        catch (DbUpdateException ex)
        {
            ModelState.AddModelError(string.Empty, DbErrors.Describe(ex));
            return View(model);
        }
    }

    // POST: Stations/Delete/5
    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Delete(int id)
    {
        var station = await _context.Stations.FindAsync(id);
        if (station != null)
        {
            try
            {
                _context.Stations.Remove(station);
                await _context.SaveChangesAsync();
                TempData["Success"] = "Станция удалена.";
            }
            catch (DbUpdateException)
            {
                // ON DELETE RESTRICT: на станцию ссылаются рейсы
                TempData["Error"] = "Нельзя удалить станцию: на неё ссылаются рейсы.";
            }
        }
        return RedirectToAction(nameof(Index));
    }
}
