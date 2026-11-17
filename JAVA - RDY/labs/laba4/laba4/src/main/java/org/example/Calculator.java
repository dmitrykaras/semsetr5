import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.TreeSet;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Калькулятор на ExecutorService с фиксированным числом потоков
 */
final class Calculator {

    /** Запись о выполненной задаче для итогового отчёта */
    private record Entry(int id, long a, long b, long result, boolean ok,
                         String worker, long submitMs, long startMs, long endMs) { }

    private final ExecutorService pool;
    private final int poolSize;
    private final long t0 = System.nanoTime();
    private final AtomicInteger ids = new AtomicInteger();
    private final List<Entry> history = new ArrayList<>(); // защищено this
    private int busy = 0; // потоков, выполняющих задачу
    private int waiting = 0; // задач, которые ещё не начались

    Calculator(int poolSize) {
        this.poolSize = poolSize;
        AtomicInteger n = new AtomicInteger(1);
        this.pool = Executors.newFixedThreadPool(poolSize,
                r -> new Thread(r, "worker-" + n.getAndIncrement()));
    }

    // API

    /** Отправляет задачу «a + b» в пул. delayMs — искусственная задержка */
    Future<Long> add(long a, long b, long delayMs) {
        final int id = ids.incrementAndGet();
        final long submitMs;
        synchronized (this) {
            submitMs = now();
            boolean allBusy = busy + waiting >= poolSize;
            waiting++;
            String msg = Ansi.paint(Ansi.YELLOW, "→ #" + id)
                    + " отправлена: " + a + " + " + b;
            if (allBusy) {
                msg += "   " + Ansi.paint(Ansi.BOLD + Ansi.RED,
                        "▲ ВСЕ ПОТОКИ ЗАНЯТЫ — задача ждёт в очереди");
            }
            log(msg);
        }
        return pool.submit(() -> execute(id, a, b, delayMs, submitMs));
    }

    /** Корректно останавливает пул и ждёт завершения всех задач */
    void close() throws InterruptedException {
        pool.shutdown();
        pool.awaitTermination(1, TimeUnit.MINUTES);
    }

    // выполнение
    private long execute(int id, long a, long b, long delayMs, long submitMs)
            throws InterruptedException {
        String worker = Thread.currentThread().getName();
        long start;
        synchronized (this) {
            waiting--;
            busy++;
            start = now();
            log(Ansi.paint(Ansi.CYAN, "► " + worker) + " взял задачу #" + id
                    + " (ждала в очереди " + (start - submitMs) + " мс)");
        }

        long result = 0;
        boolean ok = false;
        try {
            Thread.sleep(delayMs); // имитация долгой операции
            result = Math.addExact(a, b); // при переполнении — ArithmeticException
            ok = true;
            return result;
        } finally {
            synchronized (this) {
                long end = now();
                busy--;
                history.add(new Entry(id, a, b, result, ok, worker, submitMs, start, end));
                if (ok) {
                    log(Ansi.paint(Ansi.GREEN, "✔ " + worker) + " закончил #" + id + ": "
                            + a + " + " + b + " = "
                            + Ansi.paint(Ansi.BOLD + Ansi.GREEN, String.valueOf(result)));
                } else {
                    log(Ansi.paint(Ansi.RED, "✘ " + worker) + " #" + id
                            + ": ошибка вычисления " + a + " + " + b);
                }
            }
        }
    }

    // вывод
    private long now() {
        return (System.nanoTime() - t0) / 1_000_000;
    }

    /** Строка журнала: время, событие, состояние пула. Вызывать под this */
    private void log(String message) {
        String time = String.format(Locale.ROOT, "[%5.2fs]", now() / 1000.0);
        System.out.println(Ansi.paint(Ansi.GRAY, time) + " " + message + "   " + statusBar());
    }

    private String statusBar() {
        int occupied = Math.min(poolSize, busy + waiting);
        int queue = Math.max(0, busy + waiting - poolSize);
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < poolSize; i++) {
            sb.append(i < occupied ? Ansi.paint(Ansi.RED, "■") : Ansi.paint(Ansi.GREEN, "□"));
        }
        sb.append("] ").append(occupied).append('/').append(poolSize).append(" занято");
        if (queue > 0) {
            sb.append(Ansi.paint(Ansi.YELLOW, ", очередь: " + queue));
        }
        return sb.toString();
    }

    // отчёт

    /** Итоговый отчёт: таблица, диаграмма по потокам и статистика */
    synchronized void report() {
        if (history.isEmpty()) {
            return;
        }
        List<Entry> list = new ArrayList<>(history);
        list.sort(Comparator.comparingInt(Entry::id));

        Ansi.section("Итоговая таблица");
        System.out.println(Ansi.paint(Ansi.BOLD, String.format(Locale.ROOT,
                " %2s  %-25s %-21s %-9s %10s %12s",
                "#", "выражение", "результат", "поток", "ожидание", "выполнение")));
        for (Entry e : list) {
            String result = e.ok() ? String.valueOf(e.result()) : "ОШИБКА (переполнение)";
            String line = String.format(Locale.ROOT, " %2d  %-25s %-21s %-9s %7d мс %9d мс",
                    e.id(), e.a() + " + " + e.b(), result, e.worker(),
                    e.startMs() - e.submitMs(), e.endMs() - e.startMs());
            System.out.println(Ansi.paint(e.ok() ? Ansi.RESET : Ansi.RED, line));
        }

        printGantt(list);
        printStats(list);
    }

    private void printGantt(List<Entry> list) {
        final int step = 100; // 1 символ = 100 мс
        long total = list.stream().mapToLong(Entry::endMs).max().orElse(0);
        int width = (int) (total / step) + 2;

        Ansi.section("Диаграмма загрузки потоков (1 символ = 100 мс)");
        TreeSet<String> workers = new TreeSet<>();
        list.forEach(e -> workers.add(e.worker()));

        for (String w : workers) {
            String[] cells = new String[width];
            Arrays.fill(cells, Ansi.paint(Ansi.GRAY, "·"));
            for (Entry e : list) {
                if (!e.worker().equals(w)) {
                    continue;
                }
                int from = (int) (e.startMs() / step);
                int to = (int) (e.endMs() / step);
                for (int i = from; i <= to && i < width; i++) {
                    String label = (i == from) ? String.valueOf(e.id() % 10) : " ";
                    if (!Ansi.enabled && i != from) {
                        label = "=";
                    }
                    cells[i] = Ansi.block(e.id() - 1, label);
                }
            }
            System.out.println(" " + String.format("%-9s", w) + "│" + String.join("", cells));
        }

        char[] line = new char[width];
        Arrays.fill(line, '─');
        System.out.println(Ansi.paint(Ansi.GRAY, " ".repeat(10) + "└" + new String(line)));

        StringBuilder labels = new StringBuilder(" ".repeat(11));
        for (int sec = 0; sec * (1000 / step) < width; sec++) {
            String t = sec + "с";
            labels.append(t).append(" ".repeat(Math.max(0, 1000 / step - t.length())));
        }
        System.out.println(Ansi.paint(Ansi.GRAY, labels.toString()));
        System.out.println(Ansi.paint(Ansi.GRAY, "  Цифра в блоке — номер задачи."));
    }

    private void printStats(List<Entry> list) {
        long sequential = list.stream().mapToLong(e -> e.endMs() - e.startMs()).sum();
        long wall = list.stream().mapToLong(Entry::endMs).max().orElse(0)
                - list.stream().mapToLong(Entry::startMs).min().orElse(0);
        double avgWait = list.stream()
                .mapToLong(e -> e.startMs() - e.submitMs()).average().orElse(0);
        double speedup = (double) sequential / Math.max(1, wall);

        Ansi.section("Статистика");
        print("  Потоков в пуле:               %d", poolSize);
        print("  Задач выполнено:              %d", list.size());
        print("  Если выполнять по очереди:    %.2f с", sequential / 1000.0);
        print("  Фактическое время (пул):      %.2f с", wall / 1000.0);
        print("  Среднее ожидание в очереди:   %.0f мс", avgWait);
        System.out.println(Ansi.paint(Ansi.BOLD + Ansi.GREEN,
                String.format(Locale.ROOT, "  Ускорение:                    ×%.2f", speedup)));
    }

    private static void print(String format, Object value) {
        System.out.println(String.format(Locale.ROOT, format, value));
    }
}
