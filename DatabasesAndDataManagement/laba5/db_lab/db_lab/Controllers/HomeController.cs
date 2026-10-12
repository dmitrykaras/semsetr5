using Microsoft.AspNetCore.Mvc;

namespace RailwayBooking.Controllers;

public class HomeController : Controller
{
    public IActionResult Index() => View();

    public IActionResult Error() => View();
}
