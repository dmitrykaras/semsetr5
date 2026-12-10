import java.util.concurrent.ThreadLocalRandom;

/**
 * Два потока, выводящие символы строки
 */
final class CharPrinting {

    private CharPrinting() { }

    /** Поток печатает свою строку посимвольно со случайной паузой */
    private static final class CharPrinter implements Runnable {
        private final String text;

        CharPrinter(String text) {
            this.text = text;
        }

        @Override
        public void run() {
            for (char ch : text.toCharArray()) {
                System.out.print(ch);
                System.out.flush();
                pause(60, 160);
            }
        }
    }

    /** Общий объект: хранит строку и позицию следующего символа */
    private static final class Relay {
        private final String text;
        private int position = 0;

        Relay(String text) {
            this.text = text;
        }

        /** Печатает символ, если наступила очередь потока. false - строка закончилась */
        synchronized boolean printNext(int parity) throws InterruptedException {
            while (position < text.length() && position % 2 != parity) {
                wait();
            }
            if (position >= text.length()) {
                notifyAll();
                return false;
            }
            System.out.print(text.charAt(position));
            System.out.flush();
            position++;
            notifyAll();
            return true;
        }
    }

    private static final class RelayTask implements Runnable {
        private final Relay relay;
        private final int parity;

        RelayTask(Relay relay, int parity) {
            this.relay = relay;
            this.parity = parity;
        }

        @Override
        public void run() {
            try {
                while (relay.printNext(parity)) {
                    pause(90, 140); // работа вне блокировки
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    static void run() throws InterruptedException {
        System.out.println();
        System.out.println("Задание 1. Два потока выводят символы строки.");
        System.out.println();

        System.out.println("а) без синхронизации, каждый поток печатает свою строку:");
        System.out.print("   ");
        Thread a = new Thread(new CharPrinter("Hello, Java!"), "Поток-1");
        Thread b = new Thread(new CharPrinter("MULTITHREADING"), "Поток-2");
        a.start();
        b.start();
        a.join();
        b.join();
        System.out.println();
        System.out.println();

        System.out.println("б) по очереди: Поток-1 печатает чётные символы, Поток-2 - нечётные:");
        System.out.print("   ");
        Relay relay = new Relay("Многопоточность в Java работает!");
        Thread c = new Thread(new RelayTask(relay, 0), "Поток-1");
        Thread d = new Thread(new RelayTask(relay, 1), "Поток-2");
        c.start();
        d.start();
        c.join();
        d.join();
        System.out.println();
    }

    private static void pause(int minMs, int maxMs) {
        try {
            Thread.sleep(ThreadLocalRandom.current().nextInt(minMs, maxMs));
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
