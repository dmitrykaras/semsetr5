import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.Scanner;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Main {

    private static final Pattern EXPRESSION =
            Pattern.compile("^\\s*(-?\\d+)\\s*\\+\\s*(-?\\d+)\\s*$");

    public static void main(String[] args) throws Exception {
        System.setOut(new PrintStream(
                new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8));

        System.out.println("Лабораторная работа №4. Многопоточность в Java.");

        Scanner in = new Scanner(System.in, StandardCharsets.UTF_8);
        while (true) {
            printMenu();
            if (!in.hasNextLine()) {
                return;
            }
            String line = in.nextLine().trim();
            switch (line) {
                case "0" -> {
                    return;
                }
                case "1" -> CharPrinting.run();
                case "2" -> runCalculatorDemo();
                case "3" -> runCalculatorInteractive(in);
                default -> System.out.println("Такого пункта нет.");
            }
        }
    }

    private static void printMenu() {
        System.out.println();
        System.out.println("1 - вывод строки двумя потоками");
        System.out.println("2 - калькулятор на пуле потоков");
        System.out.println("3 - калькулятор в интерактивном режиме");
        System.out.println("0 - выход");
        System.out.print("Выбор: ");
    }

    // Задание 2: 9 задач на пул из 3 потоков, последняя - с переполнением long
    private static void runCalculatorDemo() throws Exception {
        System.out.println();
        System.out.println("Задание 2. Калькулятор на ExecutorService.");
        System.out.println("Пул из 3 потоков, время выполнения задачи 1-2 с.");
        System.out.println("Задачи отправляются каждые 250 мс, а выполняются дольше,");
        System.out.println("поэтому все потоки быстро оказываются заняты.");
        System.out.println();

        Calculator calc = new Calculator(3, true);
        Random random = new Random(42);
        List<Future<Long>> futures = new ArrayList<>();

        for (int i = 0; i < 8; i++) {
            long a = 10 + random.nextInt(90);
            long b = 10 + random.nextInt(90);
            futures.add(calc.add(a, b, 1000 + random.nextInt(1000)));
            Thread.sleep(250);
        }
        futures.add(calc.add(Long.MAX_VALUE, 1, 700)); // переполнение long

        // Future.get() ждёт результат, ошибка задачи приходит как ExecutionException
        for (int i = 0; i < futures.size(); i++) {
            try {
                futures.get(i).get();
            } catch (ExecutionException e) {
                System.out.println("Задача " + (i + 1) + " завершилась с ошибкой: "
                        + e.getCause().getMessage());
            }
        }
        calc.close();
        calc.printResults();
    }

    // Задание 2 в интерактивном режиме: пул из 2 потоков, задержка 4 с
    private static void runCalculatorInteractive(Scanner in) throws Exception {
        System.out.println();
        System.out.println("Калькулятор в интерактивном режиме.");
        System.out.println("Пул из 2 потоков, время выполнения задачи 4 с.");
        System.out.println("Введите выражение, например 12 + 30.");
        System.out.println("Пустая строка - завершить работу.");
        System.out.println();

        Calculator calc = new Calculator(2, false);
        while (in.hasNextLine()) {
            System.out.print("> ");
            String line = in.nextLine().trim();
            if (line.isEmpty() || line.equalsIgnoreCase("exit")) {
                break;
            }
            Matcher m = EXPRESSION.matcher(line);
            if (!m.matches()) {
                System.out.println("Неверный формат, пример: 12 + 30");
                continue;
            }
            try {
                calc.add(Long.parseLong(m.group(1)), Long.parseLong(m.group(2)), 4000);
            } catch (NumberFormatException e) {
                System.out.println("Слишком большое число");
            }
        }
        System.out.println();
        System.out.println("Ожидание выполнения задач...");
        calc.close();
        calc.printResults();
    }
}
