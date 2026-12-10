package ru.pgups.cdn;

import java.util.Arrays;

/**
 * Результаты одного прогона имитационной модели.
 */
public final class SimResult {

    public final ModelConfig config;

    /** Среднее время отклика системы, мс. */
    public final double meanMs;
    /** Среднеквадратическое отклонение времени отклика, мс. */
    public final double sdMs;
    /** Минимальное и максимальное время отклика, мс. */
    public final double minMs;
    public final double maxMs;
    /** Квантили времени отклика, мс. */
    public final double p50Ms;
    public final double p95Ms;
    public final double p99Ms;
    /** Полуширина 95%-го доверительного интервала для среднего, мс. */
    public final double ci95Ms;

    /** Число запросов, учтённых в статистике (без прогрева). */
    public final int samples;
    /** Число попаданий и промахов. */
    public final long hits;
    public final long misses;

    /** Измеренная загрузка origin-сервера. */
    public final double originUtilization;
    /** Среднее число запросов на origin (в очереди и на обслуживании). */
    public final double originAvgInSystem;
    /** Средняя длина очереди ожидания на origin. */
    public final double originAvgWaiting;
    /** Максимальная длина очереди на origin. */
    public final int originMaxQueue;
    /** Средняя загрузка edge-серверов. */
    public final double edgeUtilization;
    /** Среднее число запросов в системе на одном edge-сервере. */
    public final double edgeAvgInSystem;
    /** Максимальная длина очереди на edge-серверах. */
    public final int edgeMaxQueue;

    /** Измеренная интенсивность потока промахов (фактическая нагрузка на origin), 1/с. */
    public final double measuredOriginRate;
    /** Измеренная доля промахов. */
    public final double measuredMissRatio;
    /** Длительность моделируемого интервала, с. */
    public final double elapsedSeconds;

    /** Времена отклика всех запросов, мс (для дополнительной обработки). */
    private final double[] responseMs;

    SimResult(ModelConfig config, double[] responseMs, int samples, long hits, long misses,
              double[] stats, double originUtilization, double originAvgInSystem,
              double originAvgWaiting, int originMaxQueue, double edgeUtilization,
              double edgeAvgInSystem, int edgeMaxQueue, double measuredOriginRate,
              double measuredMissRatio, double elapsedSeconds) {
        this.config = config;
        this.responseMs = responseMs;
        this.samples = samples;
        this.hits = hits;
        this.misses = misses;
        this.meanMs = stats[0];
        this.sdMs = stats[1];
        this.minMs = stats[2];
        this.maxMs = stats[3];
        this.p50Ms = stats[4];
        this.p95Ms = stats[5];
        this.p99Ms = stats[6];
        this.ci95Ms = stats[7];
        this.originUtilization = originUtilization;
        this.originAvgInSystem = originAvgInSystem;
        this.originAvgWaiting = originAvgWaiting;
        this.originMaxQueue = originMaxQueue;
        this.edgeUtilization = edgeUtilization;
        this.edgeAvgInSystem = edgeAvgInSystem;
        this.edgeMaxQueue = edgeMaxQueue;
        this.measuredOriginRate = measuredOriginRate;
        this.measuredMissRatio = measuredMissRatio;
        this.elapsedSeconds = elapsedSeconds;
    }

    /** Средние времена отклика по последовательным блокам запросов. */
    public double[] blockMeansMs(int blocks) {
        double[] result = new double[blocks];
        int from = config.warmup();
        int total = responseMs.length - from;
        int size = total / blocks;
        for (int b = 0; b < blocks; b++) {
            int start = from + b * size;
            int end = (b == blocks - 1) ? responseMs.length : start + size;
            double sum = 0.0;
            for (int i = start; i < end; i++) {
                sum += responseMs[i];
            }
            result[b] = sum / (end - start);
        }
        return result;
    }

    /** Возвращает копию массива времён отклика. */
    public double[] responseTimesMs() {
        return Arrays.copyOf(responseMs, responseMs.length);
    }
}
