package ru.pgups.railway.bench;

import ru.pgups.railway.bench.Model.Order;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.Callable;
import java.util.SplittableRandom;

/**
 * Бенчмарк PostgreSQL и MongoDB. Запуск (НЕ вместе со Spring-приложением, по одной БД за раз):
 *
 *   --db=postgres | mongo        какая СУБД (mongo прогоняет обе схемы: A и B)
 *   --scales=1000,10000,100000   число заказов на каждом шаге
 *   --durability=strict|relaxed  strict: фиксация на диск при каждой записи в обеих СУБД (по умолчанию)
 *   --out=bench-results.csv      файл результатов (дописывается)
 *   --scenarios=a,b,c            только указанные сценарии (загрузка и размер выполняются всегда)
 *   --suite=true                 серия прогонов целиком: --repeats=3 --durabilities=strict,relaxed
 *                                (сам переключает контейнеры docker compose, пишет в bench-suite.csv)
 *   --seed=42
 */
public final class BenchMain {

    /** Метка прогона (r1, r2, ... в режиме suite) - попадает в последний столбец CSV */
    private static String runId = "manual";

    private record Config(long seed, Path out, String pgUrl, String mongoUri) {
    }

    /** null = все сценарии */
    private static Set<String> enabled = null;

    private static final String HEADER =
            "db,variant,durability,scale,scenario,ops,total_ms,mean_ms,p50_ms,p95_ms,p99_ms,max_ms,value,run";

    private record Stats(int ops, double totalMs, double mean, double p50, double p95, double p99,
                         double max, double value) {
        static Stats of(double[] lat, double value) {
            double[] s = lat.clone();
            Arrays.sort(s);
            double sum = 0;
            for (double x : lat) sum += x;
            return new Stats(lat.length, sum, sum / lat.length, pct(s, 0.50), pct(s, 0.95), pct(s, 0.99),
                    s[s.length - 1], value);
        }

        static Stats total(int ops, double totalMs, double value) {
            return new Stats(ops, totalMs, totalMs / ops, Double.NaN, Double.NaN, Double.NaN, Double.NaN, value);
        }

        static Stats valueOnly(double value) {
            return new Stats(1, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, value);
        }

        private static double pct(double[] sorted, double q) {
            int idx = (int) Math.min(sorted.length - 1, Math.ceil(q * sorted.length) - 1);
            return sorted[Math.max(0, idx)];
        }
    }

    @FunctionalInterface
    private interface Op {
        /** Возвращает «полезный результат» операции (число строк / сумму) */
        long run(int i) throws Exception;
    }

    public static void main(String[] args) throws Exception {
        Map<String, String> a = parse(args);
        List<Long> scales = Arrays.stream(a.getOrDefault("scales", "1000,10000,100000").split(","))
                .map(String::trim).map(Long::parseLong).toList();
        boolean suite = Boolean.parseBoolean(a.getOrDefault("suite", "false"));
        Path out = Path.of(a.getOrDefault("out", suite ? "bench-suite.csv" : "bench-results.csv"));
        if (a.containsKey("scenarios")) {
            enabled = Set.of(a.get("scenarios").split(","));
        }
        Config cfg = new Config(
                Long.parseLong(a.getOrDefault("seed", "42")), out,
                a.getOrDefault("pg-url", "jdbc:postgresql://localhost:5434/railway?reWriteBatchedInserts=true"),
                a.getOrDefault("mongo-uri", "mongodb://localhost:27018"));

        if (!Files.exists(out)) {
            Files.writeString(out, HEADER + System.lineSeparator(), StandardCharsets.UTF_8);
        }

        if (suite) {
            // Автоматический серийный прогон: повторы x режимы записи x СУБД.
            // Порядок СУБД чередуется от повтора к повтору, чтобы не было систематического смещения.
            int repeats = Integer.parseInt(a.getOrDefault("repeats", "3"));
            List<String> durabilities = Arrays.asList(a.getOrDefault("durabilities", "strict,relaxed").split(","));
            for (int r = 1; r <= repeats; r++) {
                List<String> order = (r % 2 == 1) ? List.of("postgres", "mongo") : List.of("mongo", "postgres");
                for (String durability : durabilities) {
                    for (String db : order) {
                        System.out.printf("%n##### повтор %d из %d, durability=%s, СУБД=%s #####%n",
                                r, repeats, durability, db);
                        startOnly(db);
                        runOne(db, scales, durability, "r" + r, cfg);
                    }
                }
            }
        } else {
            runOne(a.getOrDefault("db", "postgres"), scales, a.getOrDefault("durability", "strict"),
                    a.getOrDefault("run", "manual"), cfg);
        }
        System.out.println("Готово. Результаты: " + out.toAbsolutePath());
    }

    private static void runOne(String dbKind, List<Long> scales, String durability, String run, Config cfg)
            throws Exception {
        runId = run;
        boolean strict = !durability.equals("relaxed");
        System.out.printf("СУБД=%s, масштабы=%s, durability=%s, seed=%d, run=%s, результаты -> %s%n",
                dbKind, scales, durability, cfg.seed(), run, cfg.out().toAbsolutePath());
        for (long scale : scales) {
            DataGenerator gen = new DataGenerator(cfg.seed(), scale);
            List<Store> stores = new ArrayList<>();
            if (dbKind.equals("postgres")) {
                stores.add(connectPostgres(cfg, strict));
            } else if (dbKind.equals("mongo")) {
                stores.add(new MongoStore(cfg.mongoUri(), "railway_bench_a", false, strict));
                stores.add(new MongoStore(cfg.mongoUri(), "railway_bench_b", true, strict));
            } else {
                throw new IllegalArgumentException("--db должен быть postgres или mongo");
            }
            for (Store store : stores) {
                try (store) {
                    runScale(store, gen, scale, durability, cfg.out());
                }
            }
        }
    }

    private static Store connectPostgres(Config cfg, boolean strict) throws Exception {
        SQLException last = null;
        for (int i = 0; i < 30; i++) {
            try {
                return new PostgresStore(cfg.pgUrl(), "postgres", "postgres", strict);
            } catch (SQLException e) {
                last = e;
                Thread.sleep(2000);
            }
        }
        throw last;
    }

    /** Оставляет запущенной только нужную БД (вторую останавливает) и даёт ей время «успокоиться» */
    private static void startOnly(String db) throws Exception {
        String keep = db.equals("postgres") ? "db" : "mongo";
        String drop = db.equals("postgres") ? "mongo" : "db";
        docker("compose", "stop", drop);
        docker("compose", "up", "-d", keep);
        Thread.sleep(30_000);
    }

    private static void docker(String... args) throws Exception {
        List<String> cmd = new ArrayList<>();
        cmd.add("docker");
        cmd.addAll(Arrays.asList(args));
        int rc = new ProcessBuilder(cmd).inheritIO().start().waitFor();
        if (rc != 0) {
            throw new IllegalStateException("docker " + String.join(" ", args) + " завершился с кодом " + rc);
        }
    }

    private static void runScale(Store store, DataGenerator gen, long scale, String durability, Path out)
            throws Exception {
        System.out.printf("%n=== %s | %d заказов ===%n", store.variant(), scale);
        store.reset();

        // ---- массовая загрузка (генерация данных в замер не входит) ----
        long loadNs = 0;
        final int passengerBatch = 5000;
        for (long from = 1; from <= gen.passengers; from += passengerBatch) {
            long to = Math.min(gen.passengers, from + passengerBatch - 1);
            var batch = gen.passengers(from, to);
            long t0 = System.nanoTime();
            store.insertPassengers(batch);
            loadNs += System.nanoTime() - t0;
        }
        for (long from = 1; from <= gen.cards; from += passengerBatch) {
            long to = Math.min(gen.cards, from + passengerBatch - 1);
            var batch = gen.cards(from, to);
            long t0 = System.nanoTime();
            store.insertCards(batch);
            loadNs += System.nanoTime() - t0;
        }
        final int orderBatch = 1000;
        for (long from = 1; from <= scale; from += orderBatch) {
            long to = Math.min(scale, from + orderBatch - 1);
            List<Order> batch = gen.orders(from, to);
            long t0 = System.nanoTime();
            store.insertOrders(batch);
            loadNs += System.nanoTime() - t0;
            if (from % (orderBatch * 100L) == 1 && scale >= 100_000) {
                System.out.printf("  загружено заказов: %d / %d%n", to, scale);
            }
        }
        double loadMs = loadNs / 1e6;
        emit(out, store, durability, scale, "bulk_load",
                Stats.total((int) scale, loadMs, scale / (loadMs / 1000.0)));   // value = заказов в секунду
        store.afterLoad();
        emit(out, store, durability, scale, "size_mb", Stats.valueOnly(store.sizeBytes() / 1048576.0));

        // ---- сценарии чтения (одни и те же id у всех СУБД: seed одинаковый) ----
        long seed = gen.seed;
        SplittableRandom r1 = new SplittableRandom(seed + 1);
        scenario(out, store, durability, scale, "order_full",
                () -> measure(500, 3000, i -> store.orderFull(1 + r1.nextLong(scale))));

        SplittableRandom r2 = new SplittableRandom(seed + 2);
        scenario(out, store, durability, scale, "tickets_by_train",
                () -> measure(100, 1000, i -> store.ticketsByTrain(DataGenerator.train(1 + r2.nextInt(gen.trains)))));

        SplittableRandom r3 = new SplittableRandom(seed + 3);
        scenario(out, store, durability, scale, "orders_of_card",
                () -> measure(500, 3000, i -> store.ordersOfCard(1 + r3.nextLong(gen.cards))));

        int aggWarmup = scale <= 100_000 ? 1 : 0;
        int aggRuns = scale <= 100_000 ? 5 : 3;
        scenario(out, store, durability, scale, "aggregation_revenue",
                () -> measure(aggWarmup, aggRuns, i -> store.revenueChecksum()));   // value = сумма в копейках

        // ---- сценарии записи (после чтения, т.к. меняют данные) ----
        SplittableRandom r4 = new SplittableRandom(seed + 4);
        scenario(out, store, durability, scale, "update_ticket",
                () -> measure(200, 2000, i -> {
                    long orderId = 1 + r4.nextLong(scale);
                    store.updateTicketPrice(orderId * 10 + 1, 1000 + (i % 50) * 10);
                    return 1;
                }));

        List<Order> newOrders = gen.orders(scale + 1, scale + 1100);
        scenario(out, store, durability, scale, "create_order",
                () -> measure(100, 1000, i -> {
                    store.createOrder(newOrders.get(i));
                    return 1;
                }));
    }

    private static void scenario(Path out, Store store, String durability, long scale, String name,
                                 Callable<Stats> body) throws Exception {
        if (enabled != null && !enabled.contains(name)) return;
        emit(out, store, durability, scale, name, body.call());
    }

    private static Stats measure(int warmup, int ops, Op op) throws Exception {
        for (int i = 0; i < warmup; i++) op.run(i);
        double[] lat = new double[ops];
        double returned = 0;
        for (int i = 0; i < ops; i++) {
            long t0 = System.nanoTime();
            long r = op.run(warmup + i);
            lat[i] = (System.nanoTime() - t0) / 1e6;
            returned += r;
        }
        return Stats.of(lat, returned / ops);
    }

    private static void emit(Path out, Store s, String durability, long scale, String scenario, Stats st)
            throws IOException {
        String line = String.join(",", s.db(), s.variant(), durability, Long.toString(scale), scenario,
                Integer.toString(st.ops()), f(st.totalMs()), f(st.mean()), f(st.p50()), f(st.p95()),
                f(st.p99()), f(st.max()), f(st.value()), runId);
        Files.writeString(out, line + System.lineSeparator(), StandardCharsets.UTF_8,
                StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        System.out.printf(Locale.ROOT, "  %-20s ops=%-6d mean=%s мс  p95=%s мс  value=%s%n",
                scenario, st.ops(), f(st.mean()), f(st.p95()), f(st.value()));
    }

    private static String f(double x) {
        return Double.isNaN(x) ? "" : String.format(Locale.ROOT, "%.3f", x);
    }

    private static Map<String, String> parse(String[] args) {
        Map<String, String> m = new HashMap<>();
        for (String arg : args) {
            if (arg.startsWith("--") && arg.contains("=")) {
                int eq = arg.indexOf('=');
                m.put(arg.substring(2, eq), arg.substring(eq + 1));
            }
        }
        return m;
    }
}
