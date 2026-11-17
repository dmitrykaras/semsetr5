import java.time.LocalDate;

/** Пассажир как личность */
public class Passenger {
    private String fullName;
    private LocalDate birthDate;
    private String passportNumber;

    public Passenger(String fullName, LocalDate birthDate, String passportNumber) {
        this.fullName = fullName;
        this.birthDate = birthDate;
        this.passportNumber = passportNumber;
    }

    public String getFullName() { return fullName; }
    public void setFullName(String fullName) { this.fullName = fullName; }
    public LocalDate getBirthDate() { return birthDate; }
    public void setBirthDate(LocalDate birthDate) { this.birthDate = birthDate; }
    public String getPassportNumber() { return passportNumber; }
    public void setPassportNumber(String passportNumber) { this.passportNumber = passportNumber; }

    @Override
    public String toString() {
        return fullName + " (д.р. " + birthDate + ", паспорт " + passportNumber + ")";
    }
}
