import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

public class CsvProcessor {

    public static void main(String[] args) {
        String filePath = "data.csv";
        String delimiter = ";";
        List<String> updatedLines = new ArrayList<>();

        // Чтение строго в UTF-8
        try (BufferedReader br = Files.newBufferedReader(Paths.get(filePath), StandardCharsets.UTF_8)) {
            String line;
            while ((line = br.readLine()) != null) {

                String[] cells = line.split(delimiter);
                double rowSum = 0.0;
                boolean hasNumbers = false;

                for (String cell : cells) {
                    try {
                        double value = Double.parseDouble(cell.trim().replace(",", "."));
                        rowSum += value;
                        hasNumbers = true;
                    } catch (NumberFormatException ignored) {
                        // Игнорируем заголовок и текстовые ячейки
                    }
                }

                if (hasNumbers) {
                    updatedLines.add(line + delimiter + rowSum);
                } else {
                    updatedLines.add(line + delimiter + "Сумма_строки");
                }
            }
        } catch (IOException e) {
            System.err.println("Ошибка чтения: " + e.getMessage());
            return;
        }

        // Запись строго в UTF-8
        try (BufferedWriter bw = Files.newBufferedWriter(Paths.get(filePath), StandardCharsets.UTF_8)) {
            for (String updatedLine : updatedLines) {
                bw.write(updatedLine);
                bw.newLine();
            }
            System.out.println("Файл успешно обновлен!");
        } catch (IOException e) {
            System.err.println("Ошибка записи: " + e.getMessage());
        }
    }
}