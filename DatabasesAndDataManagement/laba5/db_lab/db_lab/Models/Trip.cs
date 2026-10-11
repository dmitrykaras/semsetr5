using System.Net.Sockets;

namespace RailwayBooking.Models;

public class Trip
{
    public int ID { get; set; }
    public string TrainNumber { get; set; } = string.Empty;

    public int DepartureStationID { get; set; }
    public Station? DepartureStation { get; set; }

    public int ArrivalStationID { get; set; }
    public Station? ArrivalStation { get; set; }

    public DateTime DepartureTime { get; set; }
    public DateTime ArrivalTime { get; set; }

    public List<Ticket> Tickets { get; set; } = new();
}