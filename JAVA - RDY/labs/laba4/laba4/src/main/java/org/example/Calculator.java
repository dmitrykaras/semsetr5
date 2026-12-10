import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Калькулятор на ExecutorService с фиксированным числом потоков
 */
final class Calculator {

    /** Запись о выполненной задаче для итоговой таблицы */
    private record Entry(int id, long a, long b, long result, boolean ok,
                         String worker, long submitMs, long startMs, long endMs) { }

    private final ExecutorService pool;
    private final int poolSize;
    private final boolean verbose; // печатать журнал выполнения задач
    private final long t0 = System.nanoTime();
    private final AtomicInteger ids = new AtomicInteger();
    private final List<Entry> history = new ArrayList<>(); // доступ под this
    private int busy = 0; // потоков, выполняющих задачу
    private int waiting = 0; // задач, которые ещё не начались

    Calculator(int poolSize, boolean verbose) {
        this.poolSize = poolSize;
        this.verbose = verbose;
        AtomicInteger n = new AtomicInteger(1);
        this.pool = Executors.newFixedThreadPool(poolSize,
                r -> new Thread(r, "Поток-" + n.getAndIncrement()));
    }

    /** Отправляет задачу «a + b» в пул. delayMs - искусственная задержка */
    Future<Long> add(long a, long b, long delayMs) {
        int id = ids.incrementAndGet();
        long submitMs;
        synchronized (this) {
            submitMs = now();
            boolean allBusy = busy + waiting >= poolSize;
            waiting++;
            if (verbose) {
                StringBuilder line = new StringBuilder();
                line.append(time()).append("Задача ").append(id).append(" отправлена: ")
                        .append(a).append(" + ").append(b);
                if (allBusy) {
                    line.append(" (все потоки заняты, задача в очереди)");
                }
                System.out.println(line);
            }
        }
        return pool.submit(() -> execute(id, a, b, delayMs, submitMs));
    }

    /** Останавливает пул и ждёт завершения всех задач */
    void close() throws InterruptedException {
        pool.shutdown();
        pool.awaitTermination(1, TimeUnit.MINUTES);
    }

    private long execute(int id, long a, long b, long delayMs, long submitMs)
            throws InterruptedException {
        String worker = Thread.currentThread().getName();
        long start;
        synchronized (this) {
            waiting--;
            busy++;
            start = now();
            if (verbose) {
                System.out.println(time() + worker + " начал задачу " + id
                        + " (ждала в очереди " + (start - submitMs) + " мс)");
            }
        }

        long result = 0;
        boolean ok = false;
        try {
            Thread.sleep(delayMs); // имитация долгой операции
            result = Math.addExact(a, b); // при переполнении - ArithmeticException
            ok = true;
            return result;
        } finally {
            synchronized (this) {
                long end = now();
                busy--;
                history.add(new Entry(id, a, b, result, ok, worker, submitMs, start, end));
                if (verbose) {
                    if (ok) {
                        System.out.println(time() + worker + " закончил задачу " + id + ": "
                                + a + " + " + b + " = " + result);
                    } else {
                        System.out.println(time() + worker + " не смог посчитать задачу " + id
                                + ": переполнение long");
                    }
                }
            }
        }
    }

    private long now() {
        return (System.nanoTime() - t0) / 1_000_000;
    }

    /** Отметка времени для строки журнала. Вызывать под this */
    private String time() {
        return String.format(Locale.ROOT, "[%5.2f] ", now() / 1000.0);
    }

    /** Итоговая таблица задач */
    synchronized void printResults() {
        if (history.isEmpty()) {
            return;
        }
        List<Entry> list = new ArrayList<>(history);
        list.sort(Comparator.comparingInt(Entry::id));

        System.out.println();
        System.out.println("Результаты:");
        System.out.printf(Locale.ROOT, "%3s  %-26s %-12s %-9s %10s %12s%n",
                "№", "выражение", "результат", "поток", "ожидание", "выполнение");
        for (Entry e : list) {
            String result = e.ok() ? String.valueOf(e.result()) : "ошибка";
            System.out.printf(Locale.ROOT, "%3d  %-26s %-12s %-9s %7d мс %9d мс%n",
                    e.id(), e.a() + " + " + e.b(), result, e.worker(),
                    e.startMs() - e.submitMs(), e.endMs() - e.startMs());
        }

        long start = list.stream().mapToLong(Entry::startMs).min().orElse(0);
        long end = list.stream().mapToLong(Entry::endMs).max().orElse(0);
        System.out.println();
        System.out.println("Всего задач: " + list.size());
        System.out.printf(Locale.ROOT, "Время работы пула: %.2f с%n", (end - start) / 1000.0);
    }
}
