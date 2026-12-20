using Microsoft.EntityFrameworkCore;
using RailwayBooking.Models;
using System.Reflection.Emit;

namespace RailwayBooking.Data;

public class ApplicationDbContext : DbContext
{
    public ApplicationDbContext(DbContextOptions<ApplicationDbContext> options)
        : base(options)
    {
    }

    public DbSet<Station> Stations { get; set; }
    public DbSet<Passenger> Passengers { get; set; }
    public DbSet<Trip> Trips { get; set; }
    public DbSet<Ticket> Tickets { get; set; }

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        base.OnModelCreating(modelBuilder);

        // Маппинг сущностей к именованию таблиц в PostgreSQL
        modelBuilder.Entity<Station>().ToTable("Stations");
        modelBuilder.Entity<Passenger>().ToTable("Passengers");
        modelBuilder.Entity<Trip>().ToTable("Trips");
        modelBuilder.Entity<Ticket>().ToTable("Tickets");

        // Настройка связей для внешней зависимости Trips -> Stations
        modelBuilder.Entity<Trip>()
            .HasOne(t => t.DepartureStation)
            .WithMany(s => s.DepartureTrips)
            .HasForeignKey(t => t.DepartureStationID)
            .OnDelete(DeleteBehavior.Restrict);

        modelBuilder.Entity<Trip>()
            .HasOne(t => t.ArrivalStation)
            .WithMany(s => s.ArrivalTrips)
            .HasForeignKey(t => t.ArrivalStationID)
            .OnDelete(DeleteBehavior.Restrict);
    }
}