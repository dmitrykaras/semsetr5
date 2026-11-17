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
            Pattern.compile("^\\s*(-?\\d+)\\s*(?:\\+|\\s)\\s*(-?\\d+)\\s*$");

    public static void main(String[] args) throws Exception {
        System.setOut(new PrintStream(
                new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8));

        String choice = null;
        for (String arg : args) {
            if (arg.equals("--no-color")) {
                Ansi.enabled = false;
            } else {
                choice = arg;
            }
        }

        if (choice != null) {
            run(choice, new Scanner(System.in, StandardCharsets.UTF_8));
            return;
        }

        Scanner in = new Scanner(System.in, StandardCharsets.UTF_8);
        while (true) {
            printMenu();
            if (!in.hasNextLine()) {
                return;
            }
            String line = in.nextLine().trim();
            if (line.equals("0")) {
                return;
            }
            run(line, in);
        }
    }

    private static void printMenu() {
        System.out.println();
        Ansi.box("ЛАБОРАТОРНАЯ РАБОТА №4 · МНОГОПОТОЧНОСТЬ В JAVA");
        item("1", "два потока выводят символы строки");
        item("2", "калькулятор на ExecutorService (демонстрация)");
        item("3", "калькулятор в интерактивном режиме");
        item("4", "показать всё подряд");
        item("0", "выход");
        System.out.print("\nВаш выбор: ");
    }

    private static void item(String key, String title) {
        System.out.println("  " + Ansi.paint(Ansi.CYAN, key) + " — " + title);
    }

    private static void run(String choice, Scanner in) throws Exception {
        switch (choice) {
            case "1" -> {
                CharPrinting.runFree();
                CharPrinting.runAlternating();
            }
            case "2" -> runCalculatorDemo();
            case "3" -> runCalculatorInteractive(in);
            case "4", "all" -> {
                CharPrinting.runFree();
                CharPrinting.runAlternating();
                runCalculatorDemo();
            }
            default -> System.out.println("Неизвестный пункт: " + choice);
        }
    }

    // демонстрация
    /** 9 задач на 3 потока: первые три стартуют сразу, остальные ждут в очереди */

    private static void runCalculatorDemo() throws Exception {
        Ansi.section("Калькулятор: пул из 3 потоков, 9 задач с задержкой");
        System.out.println(Ansi.paint(Ansi.GRAY,
                "Задачи отправляются каждые 250 мс, каждая выполняется 1–2 с. "
                + "Последняя — с переполнением long.\n"));

        Calculator calc = new Calculator(3);
        Random random = new Random(42);
        List<Future<Long>> futures = new ArrayList<>();

        for (int i = 0; i < 8; i++) {
            long a = 10 + random.nextInt(90);
            long b = 10 + random.nextInt(90);
            futures.add(calc.add(a, b, 1000 + random.nextInt(1000)));
            Thread.sleep(250);
        }
        futures.add(calc.add(Long.MAX_VALUE, 1, 700)); // вызовет ArithmeticException

        // Future.get() ждёт результат; ошибка задачи приходит как ExecutionException
        for (int i = 0; i < futures.size(); i++) {
            try {
                futures.get(i).get();
            } catch (ExecutionException e) {
                System.out.println(Ansi.paint(Ansi.RED, "  Future #" + (i + 1)
                        + " завершился исключением: " + e.getCause()));
            }
        }
        calc.close();
        calc.report();
    }

    // интерактив
    /** Пользователь вводит «2 + 3» — задача уходит в пул из 2 потоков */
    private static void runCalculatorInteractive(Scanner in) throws Exception {
        Ansi.section("Интерактивный калькулятор: пул из 2 потоков, задержка 4 с");
        System.out.println("Вводите выражения вида " + Ansi.paint(Ansi.CYAN, "12 + 30")
                + " (или два числа через пробел).");
        System.out.println("Отправьте 3–4 выражения подряд и посмотрите, как заняты потоки.");
        System.out.println("Пустая строка или " + Ansi.paint(Ansi.CYAN, "exit")
                + " — завершить и показать отчёт.\n");

        Calculator calc = new Calculator(2);
        while (in.hasNextLine()) {
            String line = in.nextLine().trim();
            if (line.isEmpty() || line.equalsIgnoreCase("exit")) {
                break;
            }
            Matcher m = EXPRESSION.matcher(line);
            if (!m.matches()) {
                System.out.println(Ansi.paint(Ansi.RED, "  Не понял. Пример: 12 + 30"));
                continue;
            }
            try {
                calc.add(Long.parseLong(m.group(1)), Long.parseLong(m.group(2)), 4000);
            } catch (NumberFormatException e) {
                System.out.println(Ansi.paint(Ansi.RED, "  Слишком большое число"));
            }
        }
        System.out.println(Ansi.paint(Ansi.GRAY, "Ждём завершения оставшихся задач..."));
        calc.close();
        calc.report();
    }
}
