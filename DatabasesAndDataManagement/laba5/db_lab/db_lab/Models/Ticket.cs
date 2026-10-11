namespace RailwayBooking.Models;

public class Ticket
{
    public int ID { get; set; }
    public int TripID { get; set; }
    public Trip? Trip { get; set; }
    public int PassengerID { get; set; }
    public Passenger? Passenger { get; set; }
    public int SeatNumber { get; set; }
    public decimal Price { get; set; }
    public DateTime PurchaseTime { get; set; }
}