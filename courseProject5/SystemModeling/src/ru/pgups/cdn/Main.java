package ru.pgups.cdn;

import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Точка входа: проведение серии вычислительных экспериментов с моделью CDN.
 *
 * <p>Программа выполняет базовый эксперимент, проверяет точность модели по
 * независимым реализациям, исследует влияние вероятности попадания в кэш на
 * среднее время отклика, анализирует динамику очереди и сохраняет результаты
 * в файлы каталога results.</p>
 */
public final class Main {

    /** Число моделируемых запросов в каждом прогоне. */
    private static final int REQUESTS = 100_000;
    /** Число запросов, отбрасываемых как период прогрева. */
    private static final int WARMUP = 2_000;
    /** Начальное состояние датчика для основного эксперимента. */
    private static final long SEED = 42L;
    /** Число независимых реализаций для оценки точности. */
    private static final int REPLICATIONS = 10;
    /** Количество блоков при анализе динамики. */
    private static final int BLOCKS = 10;

    private static final Locale RU = Locale.forLanguageTag("ru-RU");

    private static final PrintStream CONSOLE = new PrintStream(
            new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8);
    private static final StringBuilder LOG = new StringBuilder();
    private static final List<String> KEY_VALUES = new ArrayList<>();

    private Main() {
    }

    public static void main(String[] args) throws IOException {
        Path results = Path.of("results");
        Files.createDirectories(results);

        baseExperiment(results);
        accuracyExperiment(results);
        sensitivityExperiment(results);
        blocksExperiment(results);
        controlExperiment(results);
        analyticalCurve(results);

        Files.writeString(results.resolve("report.txt"), LOG.toString(),
                StandardCharsets.UTF_8);
        Files.writeString(results.resolve("keyvalues.txt"),
                String.join("\n", KEY_VALUES), StandardCharsets.UTF_8);
        CONSOLE.println();
        CONSOLE.println("Результаты сохранены в каталог: " + results.toAbsolutePath());
    }

    /** Базовый эксперимент: P_hit = 0,8, один прогон на 100 000 запросов. */
    private static void baseExperiment(Path dir) throws IOException {
        ModelConfig cfg = config(0.8, SEED);
        SimResult sim = new Simulator(cfg).run();
        JacksonModel model = new JacksonModel(cfg);

        heading("1. БАЗОВЫЙ ЭКСПЕРИМЕНТ (P_hit = 0,8, seed = 42)");
        line("Параметры: " + cfg);
        line(String.format(RU, "Загрузка: rho_e = %.4f, rho_o = %.4f",
                cfg.edgeLoad(), cfg.originLoad()));
        line(String.format(RU, "Поток промахов: lambda_o = %.1f запросов/с",
                cfg.originArrivalRate()));
        line("");
        line("Результаты имитации:");
        line(String.format(RU, "  среднее время отклика, мс   = %8.3f", sim.meanMs));
        line(String.format(RU, "  номинальный ДИ (без учёта автокорреляции), мс = %.4f",
                sim.ci95Ms));
        line(String.format(RU, "  СКО времени отклика, мс     = %8.3f", sim.sdMs));
        line(String.format(RU, "  минимум / максимум, мс      = %.3f / %.3f",
                sim.minMs, sim.maxMs));
        line(String.format(RU, "  медиана / 95%% / 99%%, мс     = %.3f / %.3f / %.3f",
                sim.p50Ms, sim.p95Ms, sim.p99Ms));
        line(String.format(RU, "  доля попаданий в кэш        = %.4f",
                1.0 - sim.measuredMissRatio));
        line(String.format(RU, "  загрузка origin             = %.4f", sim.originUtilization));
        line(String.format(RU, "  среднее число запросов origin = %.3f",
                sim.originAvgInSystem));
        line(String.format(RU, "  средняя очередь origin      = %.3f", sim.originAvgWaiting));
        line(String.format(RU, "  максимум очереди origin     = %d", sim.originMaxQueue));
        line(String.format(RU, "  загрузка edge (средняя)     = %.4f", sim.edgeUtilization));
        line(String.format(RU, "  среднее число запросов edge = %.3f", sim.edgeAvgInSystem));
        line(String.format(RU, "  максимум очереди edge       = %d", sim.edgeMaxQueue));
        line(String.format(RU, "  длительность прогона, с     = %.3f", sim.elapsedSeconds));
        line("");
        line("Аналитическая модель (разомкнутая сеть Джексона):");
        line(String.format(RU, "  время пребывания на edge, мс   T_e = %.4f",
                model.edgeSojournMs()));
        line(String.format(RU, "  время пребывания на origin, мс T_o = %.4f",
                model.originSojournMs()));
        line(String.format(RU, "  сетевая составляющая, мс       = %.4f",
                2.0 * cfg.missProbability() * cfg.netDelayMs()));
        line(String.format(RU, "  среднее время отклика, мс     T_ан = %.4f",
                model.meanResponseMs()));
        line(String.format(RU, "  среднее число запросов в сети      = %.4f",
                model.networkMeanInSystem()));
        double dev = 100.0 * (sim.meanMs - model.meanResponseMs()) / model.meanResponseMs();
        line(String.format(RU, "  отклонение имитации, %%         = %+.3f", dev));

        kv("base.mean_ms", sim.meanMs);
        kv("base.ci95_nominal_ms", sim.ci95Ms);
        kv("base.sd_ms", sim.sdMs);
        kv("base.min_ms", sim.minMs);
        kv("base.max_ms", sim.maxMs);
        kv("base.p50_ms", sim.p50Ms);
        kv("base.p95_ms", sim.p95Ms);
        kv("base.p99_ms", sim.p99Ms);
        kv("base.hits", sim.hits);
        kv("base.misses", sim.misses);
        kv("base.pmiss", sim.measuredMissRatio);
        kv("base.origin_util", sim.originUtilization);
        kv("base.origin_avg", sim.originAvgInSystem);
        kv("base.origin_avg_wait", sim.originAvgWaiting);
        kv("base.origin_maxq", sim.originMaxQueue);
        kv("base.edge_util", sim.edgeUtilization);
        kv("base.edge_avg", sim.edgeAvgInSystem);
        kv("base.edge_maxq", sim.edgeMaxQueue);
        kv("base.origin_rate", sim.measuredOriginRate);
        kv("base.elapsed", sim.elapsedSeconds);
        kv("base.analyt_edge_ms", model.edgeSojournMs());
        kv("base.analyt_origin_ms", model.originSojournMs());
        kv("base.analyt_network_ms", 2.0 * cfg.missProbability() * cfg.netDelayMs());
        kv("base.analyt_mean_ms", model.meanResponseMs());
        kv("base.analyt_network", model.networkMeanInSystem());
        kv("base.dev_pct", dev);
        kv("base.rho_e", cfg.edgeLoad());
        kv("base.rho_o", cfg.originLoad());
        kv("base.lambda_o", cfg.originArrivalRate());
        kv("base.lambda_e", cfg.edgeArrivalRate());

        StringBuilder csv = new StringBuilder("metric;value\n");
        csv.append(String.format(RU, "T_им, мс;%.4f\n", sim.meanMs));
        csv.append(String.format(RU, "T_ан, мс;%.4f\n", model.meanResponseMs()));
        csv.append(String.format(RU, "Доверительный интервал, мс;%.4f\n", sim.ci95Ms));
        csv.append(String.format(RU, "СКО, мс;%.4f\n", sim.sdMs));
        csv.append(String.format(RU, "Загрузка origin;%.4f\n", sim.originUtilization));
        csv.append(String.format(RU, "Загрузка edge;%.4f\n", sim.edgeUtilization));
        Files.writeString(dir.resolve("base.csv"), csv.toString(), StandardCharsets.UTF_8);
        line("");
    }

    /** Оценка точности среднего по независимым реализациям при P_hit = 0,8. */
    private static void accuracyExperiment(Path dir) throws IOException {
        heading("2. ОЦЕНКА ТОЧНОСТИ ПО 10 НЕЗАВИСИМЫМ РЕАЛИЗАЦИЯМ (P_hit = 0,8)");
        ModelConfig cfg = config(0.8, SEED);
        JacksonModel model = new JacksonModel(cfg);
        double[] values = new double[REPLICATIONS];
        StringBuilder csv = new StringBuilder("run;T_ms;origin_util\n");
        line("  Реализация |  T, мс  | загрузка origin");
        line("-------------+---------+----------------");
        for (int i = 0; i < REPLICATIONS; i++) {
            SimResult sim = new Simulator(cfg.withSeed(i + 1)).run();
            values[i] = sim.meanMs;
            csv.append(String.format(RU, "%d;%.4f;%.4f\n",
                    i + 1, sim.meanMs, sim.originUtilization));
            line(String.format(RU, "      %2d      | %7.3f | %7.4f",
                    i + 1, sim.meanMs, sim.originUtilization));
        }
        double mean = Stat.mean(values);
        double sd = Stat.sd(values);
        double ci = 1.96 * sd / Math.sqrt(values.length);
        line("");
        line(String.format(RU, "  среднее по реализациям, мс  = %.4f", mean));
        line(String.format(RU, "  СКО между реализациями, мс  = %.4f", sd));
        line(String.format(RU, "  95%% доверительный интервал, мс = %.4f", ci));
        line(String.format(RU, "  аналитическое значение, мс  = %.4f",
                model.meanResponseMs()));
        double dev = 100.0 * (mean - model.meanResponseMs()) / model.meanResponseMs();
        double lo = 100.0 * (mean - ci - model.meanResponseMs()) / model.meanResponseMs();
        double hi = 100.0 * (mean + ci - model.meanResponseMs()) / model.meanResponseMs();
        line(String.format(RU, "  отклонение, %% = %+.3f (интервал %+.3f...%+.3f)",
                dev, lo, hi));
        kv("rep.mean_ms", mean);
        kv("rep.sd_ms", sd);
        kv("rep.ci95_ms", ci);
        kv("rep.dev_pct", dev);
        kv("rep.dev_lo_pct", lo);
        kv("rep.dev_hi_pct", hi);
        Files.writeString(dir.resolve("replications.csv"), csv.toString(),
                StandardCharsets.UTF_8);
        line("");
    }

    /** Исследование влияния вероятности попадания в кэш. */
    private static void sensitivityExperiment(Path dir) throws IOException {
        heading("3. ВЛИЯНИЕ ВЕРОЯТНОСТИ ПОПАДАНИЯ В КЭШ НА СРЕДНЕЕ ВРЕМЯ");
        line("(по 10 реализациям, в каждой 100 000 запросов)");
        line("");
        line(" P_hit | lambda_o | rho_o |  T_им, мс |  +-CI  |  мин   |  макс  | T_ан, мс");
        line("-------+----------+-------+-----------+--------+--------+--------+---------");
        StringBuilder csv = new StringBuilder("P_hit;lambda_o;rho_o;T_sim_mean_ms;ci95_ms;");
        csv.append("min_ms;max_ms;T_an_ms;dev_pct;origin_util;origin_avg;maxq;p95_ms\n");
        double[] variants = {0.7, 0.8, 0.9};
        for (double p : variants) {
            ModelConfig cfg = config(p, SEED);
            JacksonModel model = new JacksonModel(cfg);
            double[] values = new double[REPLICATIONS];
            double[] utils = new double[REPLICATIONS];
            double[] avgs = new double[REPLICATIONS];
            double[] p95 = new double[REPLICATIONS];
            int maxq = 0;
            for (int i = 0; i < REPLICATIONS; i++) {
                SimResult sim = new Simulator(cfg.withSeed(i + 1)).run();
                values[i] = sim.meanMs;
                utils[i] = sim.originUtilization;
                avgs[i] = sim.originAvgInSystem;
                p95[i] = sim.p95Ms;
                maxq = Math.max(maxq, sim.originMaxQueue);
            }
            double mean = Stat.mean(values);
            double sd = Stat.sd(values);
            double ci = 1.96 * sd / Math.sqrt(values.length);
            double analytic = model.meanResponseMs();
            String analyticText = Double.isInfinite(analytic)
                    ? "     inf" : String.format(RU, "%8.3f", analytic);
            line(String.format(RU, " %5.2f | %8.1f | %5.3f | %9.3f | %6.3f | %6.2f | %6.2f"
                            + " | %s",
                    p, cfg.originArrivalRate(), cfg.originLoad(), mean, ci,
                    Stat.min(values), Stat.max(values), analyticText));

            String key = "sens." + (int) Math.round(p * 100);
            kv(key + ".mean_ms", mean);
            kv(key + ".sd_ms", sd);
            kv(key + ".ci95_ms", ci);
            kv(key + ".min_ms", Stat.min(values));
            kv(key + ".max_ms", Stat.max(values));
            kv(key + ".an_ms", analytic);
            kv(key + ".origin_util", Stat.mean(utils));
            kv(key + ".origin_avg", Stat.mean(avgs));
            kv(key + ".p95", Stat.mean(p95));
            kv(key + ".maxq", maxq);
            kv(key + ".lambda_o", cfg.originArrivalRate());
            kv(key + ".rho_o", cfg.originLoad());
            if (!Double.isInfinite(analytic)) {
                kv(key + ".dev_pct", 100.0 * (mean - analytic) / analytic);
            }
            String devText = Double.isInfinite(analytic) ? ""
                    : String.format(RU, "%.3f", 100.0 * (mean - analytic) / analytic);
            String analyticCsv = Double.isInfinite(analytic) ? ""
                    : String.format(RU, "%.4f", analytic);
            csv.append(String.format(RU,
                    "%.2f;%.1f;%.3f;%.4f;%.4f;%.4f;%.4f;%s;%s;%.4f;%.4f;%d;%.4f\n",
                    p, cfg.originArrivalRate(), cfg.originLoad(), mean, ci,
                    Stat.min(values), Stat.max(values), analyticCsv, devText,
                    Stat.mean(utils), Stat.mean(avgs), maxq, Stat.mean(p95)));
        }
        Files.writeString(dir.resolve("sensitivity.csv"), csv.toString(),
                StandardCharsets.UTF_8);
        line("");
        line("  Условие стационарности: rho_o = lambda(1-P_hit)/mu_o < 1, то есть");
        line(String.format(RU, "  P_hit > 1 - mu_o/lambda = %.3f.",
                1.0 - 600.0 / 2000.0));
        line("  При P_hit = 0,7 загрузка origin");
        line("  равна единице, стационарного распределения не существует, среднее");
        line("  время конечно только на конечном интервале наблюдения и растёт");
        line("  вместе с его длительностью.");
        line("");
    }

    /** Динамика среднего времени отклика по блокам запросов. */
    private static void blocksExperiment(Path dir) throws IOException {
        heading("4. ДИНАМИКА СРЕДНЕГО ВРЕМЕНИ ОТКЛИКА ПО БЛОКАМ (seed = 42)");
        StringBuilder csv = new StringBuilder("block;P_hit;T_ms\n");
        String[] labels = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10"};
        double[][] table = new double[2][BLOCKS];
        double[] probabilities = {0.7, 0.8};
        for (int k = 0; k < probabilities.length; k++) {
            ModelConfig cfg = config(probabilities[k], SEED);
            SimResult sim = new Simulator(cfg).run();
            table[k] = sim.blockMeansMs(BLOCKS);
            for (int i = 0; i < BLOCKS; i++) {
                csv.append(String.format(RU, "%d;%.2f;%.4f\n",
                        i + 1, probabilities[k], table[k][i]));
            }
        }
        line("  Блок запросов | P_hit = 0,7 | P_hit = 0,8");
        line("----------------+-------------+------------");
        for (int i = 0; i < BLOCKS; i++) {
            line(String.format(RU, "       %-8s | %11.3f | %11.3f",
                    labels[i], table[0][i], table[1][i]));
        }
        line("");
        line(String.format(RU,
                "  Рост времени от блока 1 к блоку 10 при P_hit = 0,7: %.1f раза,",
                table[0][BLOCKS - 1] / table[0][0]));
        line(String.format(RU,
                "  при P_hit = 0,8 отношение составляет %.2f (стационарный режим).",
                table[1][BLOCKS - 1] / table[1][0]));
        kv("blocks.p07_first_ms", table[0][0]);
        kv("blocks.p07_last_ms", table[0][BLOCKS - 1]);
        kv("blocks.p07_ratio", table[0][BLOCKS - 1] / table[0][0]);
        kv("blocks.p08_first_ms", table[1][0]);
        kv("blocks.p08_last_ms", table[1][BLOCKS - 1]);
        kv("blocks.p08_ratio", table[1][BLOCKS - 1] / table[1][0]);
        Files.writeString(dir.resolve("blocks.csv"), csv.toString(), StandardCharsets.UTF_8);
        line("");
    }

    /** Контрольный эксперимент с увеличенным числом запросов. */
    private static void controlExperiment(Path dir) throws IOException {
        heading("5. КОНТРОЛЬНЫЙ ЭКСПЕРИМЕНТ: 3 ПРОГОНА ПО 1 000 000 ЗАПРОСОВ");
        JacksonModel model = new JacksonModel(config(0.8, SEED));
        double[] values = new double[3];
        StringBuilder csv = new StringBuilder("run;N;T_ms\n");
        for (int i = 0; i < values.length; i++) {
            ModelConfig cfg = new ModelConfig(1_000_000, 2000.0, 3, 800.0, 600.0,
                    0.8, 10.0, i + 1, WARMUP);
            SimResult sim = new Simulator(cfg).run();
            values[i] = sim.meanMs;
            csv.append(String.format(RU, "%d;%d;%.4f\n", i + 1, 1_000_000, sim.meanMs));
            line(String.format(RU,
                    "  прогон %d: N = 1 000 000, T = %.4f мс, L_origin = %.3f, загрузка = %.4f",
                    i + 1, sim.meanMs, sim.originAvgInSystem, sim.originUtilization));
        }
        double mean = Stat.mean(values);
        double sd = Stat.sd(values);
        double dev = 100.0 * (mean - model.meanResponseMs()) / model.meanResponseMs();
        line("");
        line(String.format(RU,
                "  среднее = %.4f мс, СКО = %.4f мс, аналитика = %.4f мс",
                mean, sd, model.meanResponseMs()));
        line(String.format(RU, "  отклонение = %+.3f %%", dev));
        kv("ctrl.mean_ms", mean);
        kv("ctrl.sd_ms", sd);
        kv("ctrl.dev_pct", dev);
        Files.writeString(dir.resolve("control.csv"), csv.toString(), StandardCharsets.UTF_8);
        line("");
    }

    /** Аналитическая зависимость среднего времени отклика от вероятности попадания. */
    private static void analyticalCurve(Path dir) throws IOException {
        heading("6. АНАЛИТИЧЕСКАЯ КРИВАЯ T(P_hit) ДЛЯ ГРАФИКА");
        StringBuilder csv = new StringBuilder("P_hit;lambda_o;rho_o;T_an_ms\n");
        for (double p = 0.60; p <= 0.951; p += 0.005) {
            ModelConfig cfg = config(p, SEED);
            JacksonModel model = new JacksonModel(cfg);
            double t = model.meanResponseMs();
            csv.append(String.format(Locale.ROOT, "%.3f;%.1f;%.4f;%s\n", p,
                    cfg.originArrivalRate(), cfg.originLoad(),
                    Double.isInfinite(t) ? "inf" : String.format(Locale.ROOT, "%.4f", t)));
        }
        Files.writeString(dir.resolve("curve.csv"), csv.toString(), StandardCharsets.UTF_8);
        line("  Кривая сохранена в curve.csv (шаг 0,005 по P_hit).");
        line("");
    }

    /** Конфигурация эксперимента с заданной вероятностью попадания. */
    private static ModelConfig config(double pHit, long seed) {
        return new ModelConfig(REQUESTS, 2000.0, 3, 800.0, 600.0, pHit, 10.0, seed, WARMUP);
    }

    private static void heading(String text) {
        write("");
        write("=".repeat(88));
        write(text);
        write("=".repeat(88));
    }

    private static void line(String text) {
        write(text);
    }

    private static void write(String text) {
        LOG.append(text).append('\n');
        CONSOLE.println(text);
    }

    private static void kv(String key, double value) {
        KEY_VALUES.add(key + "=" + String.format(Locale.ROOT, "%.6f", value));
    }

    private static void kv(String key, long value) {
        KEY_VALUES.add(key + "=" + value);
    }

    /** Элементарные выборочные характеристики по массиву значений. */
    private static final class Stat {

        private Stat() {
        }

        static double mean(double[] values) {
            double sum = 0.0;
            for (double v : values) {
                sum += v;
            }
            return sum / values.length;
        }

        static double sd(double[] values) {
            double mean = mean(values);
            double sum = 0.0;
            for (double v : values) {
                sum += (v - mean) * (v - mean);
            }
            return Math.sqrt(sum / (values.length - 1));
        }

        static double min(double[] values) {
            double min = values[0];
            for (double v : values) {
                min = Math.min(min, v);
            }
            return min;
        }

        static double max(double[] values) {
            double max = values[0];
            for (double v : values) {
                max = Math.max(max, v);
            }
            return max;
        }
    }
}
