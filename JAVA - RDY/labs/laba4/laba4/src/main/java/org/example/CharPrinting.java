import java.util.concurrent.ThreadLocalRandom;

/**
 * Два потока, последовательно выводящие символы строки
 */
final class CharPrinting {

    private CharPrinting() { }

    // вариант A

    /** Задача потока: печатает свою строку посимвольно со случайной паузой */
    private static final class CharPrinter implements Runnable {
        private final String text;
        private final String color;

        CharPrinter(String text, String color) {
            this.text = text;
            this.color = color;
        }

        @Override
        public void run() {
            for (char ch : text.toCharArray()) {
                System.out.print(Ansi.paint(color, String.valueOf(ch)));
                System.out.flush();
                pause(60, 160);
            }
        }
    }

    static void runFree() throws InterruptedException {
        Ansi.section("Вариант A: два независимых потока");
        System.out.println(Ansi.paint(Ansi.CYAN, "Поток-A") + " печатает «Hello, Java!»,  "
                + Ansi.paint(Ansi.MAGENTA, "Поток-B") + " печатает «MULTITHREADING»\n");

        Thread a = new Thread(new CharPrinter("Hello, Java!", Ansi.CYAN), "Поток-A");
        Thread b = new Thread(new CharPrinter("MULTITHREADING", Ansi.MAGENTA), "Поток-B");

        System.out.print("  ");
        a.start();
        b.start();
        a.join();
        b.join();
        System.out.println("\n\n" + Ansi.paint(Ansi.GRAY,
                "Символы перемешаны — порядок зависит от планировщика потоков."));
    }

    // вариант B
    /** Общий «эстафетный» объект: хранит строку и номер следующего символа */
    private static final class Relay {
        private final String text;
        private int position = 0;

        Relay(String text) {
            this.text = text;
        }

        /** Печатает символы, когда наступает очередь этого потока (parity) */
        void work(int parity, String color) throws InterruptedException {
            while (true) {
                synchronized (this) {
                    while (position < text.length() && position % 2 != parity) {
                        wait(); // не наша очередь — ждём
                    }
                    if (position >= text.length()) {
                        notifyAll();
                        return; // строка закончилась
                    }
                    char ch = text.charAt(position);
                    System.out.print(Ansi.paint(color, String.valueOf(ch)));
                    System.out.flush();
                    position++;
                    notifyAll(); // будим соседа
                }
                pause(90, 140); // «работа» вне блокировки
            }
        }
    }

    static void runAlternating() throws InterruptedException {
        Ansi.section("Вариант B: два потока строго по очереди (wait / notify)");
        String text = "Многопоточность в Java работает!";
        System.out.println(Ansi.paint(Ansi.CYAN, "Поток-A") + " — чётные позиции,  "
                + Ansi.paint(Ansi.MAGENTA, "Поток-B") + " — нечётные\n");

        Relay relay = new Relay(text);
        Thread a = new Thread(() -> runRelay(relay, 0, Ansi.CYAN), "Поток-A");
        Thread b = new Thread(() -> runRelay(relay, 1, Ansi.MAGENTA), "Поток-B");

        System.out.print("  ");
        a.start();
        b.start();
        a.join();
        b.join();
        System.out.println("\n\n" + Ansi.paint(Ansi.GRAY,
                "Строка собрана в правильном порядке — потоки передают друг другу эстафету."));
    }

    private static void runRelay(Relay relay, int parity, String color) {
        try {
            relay.work(parity, color);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    // утилиты

    private static void pause(int minMs, int maxMs) {
        try {
            Thread.sleep(ThreadLocalRandom.current().nextInt(minMs, maxMs));
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
