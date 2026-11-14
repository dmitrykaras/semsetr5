/** Багажная квитанция */
public class BaggageTicket extends Ticket {
    private double weightKg;

    public BaggageTicket(int ticketNumber, double price, double weightKg) {
        super(ticketNumber, price);
        this.weightKg = weightKg;
    }

    public double getWeightKg() { return weightKg; }

    @Override
    public String getDescription() {
        return "Багаж: " + weightKg + " кг";
    }
}
