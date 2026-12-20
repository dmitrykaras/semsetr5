namespace RailwayBooking.Models;

public class Station
{
    public int ID { get; set; }
    public string Name { get; set; } = string.Empty;
    public string City { get; set; } = string.Empty;

    public List<Trip> DepartureTrips { get; set; } = new();
    public List<Trip> ArrivalTrips { get; set; } = new();
}