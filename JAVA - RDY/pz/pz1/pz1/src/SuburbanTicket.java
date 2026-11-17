/** Билет на пригородную электричку */
public class SuburbanTicket extends Ticket {
    private int zone;
    private int validDays;

    public SuburbanTicket(int ticketNumber, double price, int zone, int validDays) {
        super(ticketNumber, price);
        this.zone = zone;
        this.validDays = validDays;
    }

    public int getZone() { return zone; }
    public int getValidDays() { return validDays; }

    @Override
    public String getDescription() {
        return "Пригород: зона " + zone + ", действует дней: " + validDays;
    }
}
