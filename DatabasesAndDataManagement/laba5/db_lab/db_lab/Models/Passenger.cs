using System.Net.Sockets;

namespace RailwayBooking.Models;

public class Passenger
{
    public int ID { get; set; }
    public string FullName { get; set; } = string.Empty;
    public string PassportData { get; set; } = string.Empty;
    public string? Email { get; set; }

    public List<Ticket> Tickets { get; set; } = new();
}