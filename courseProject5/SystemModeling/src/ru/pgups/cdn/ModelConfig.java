package ru.pgups.cdn;

/**
 * Параметры имитационной модели CDN с динамическим кэшированием.
 *
 * <p>Все интенсивности задаются в запросах в секунду, задержки — в миллисекундах.</p>
 */
public final class ModelConfig {

    /** Число моделируемых запросов. */
    private final int requestCount;
    /** Интенсивность входного потока запросов lambda, 1/с. */
    private final double lambda;
    /** Число edge-серверов. */
    private final int edgeCount;
    /** Производительность одного edge-сервера mu_e, 1/с. */
    private final double edgeMu;
    /** Производительность origin-сервера mu_o, 1/с. */
    private final double originMu;
    /** Вероятность попадания запроса в кэш edge-сервера (P_hit). */
    private final double pHit;
    /** Время передачи данных между edge-сервером и origin, мс (в одну сторону). */
    private final double netDelayMs;
    /** Начальное состояние датчика случайных чисел. */
    private final long seed;
    /** Число первых запросов, исключаемых из статистики (прогрев). */
    private final int warmup;

    public ModelConfig(int requestCount, double lambda, int edgeCount, double edgeMu,
                       double originMu, double pHit, double netDelayMs, long seed, int warmup) {
        if (requestCount <= 0) {
            throw new IllegalArgumentException("Число запросов должно быть положительным");
        }
        if (lambda <= 0.0 || edgeCount <= 0 || edgeMu <= 0.0 || originMu <= 0.0) {
            throw new IllegalArgumentException(
                    "Интенсивности и число серверов должны быть положительными");
        }
        if (pHit < 0.0 || pHit >= 1.0) {
            throw new IllegalArgumentException("Вероятность попадания должна лежать в [0; 1)");
        }
        if (netDelayMs < 0.0 || warmup < 0 || warmup >= requestCount) {
            throw new IllegalArgumentException("Некорректные задержка сети или прогрев");
        }
        this.requestCount = requestCount;
        this.lambda = lambda;
        this.edgeCount = edgeCount;
        this.edgeMu = edgeMu;
        this.originMu = originMu;
        this.pHit = pHit;
        this.netDelayMs = netDelayMs;
        this.seed = seed;
        this.warmup = warmup;
    }

    public int requestCount() {
        return requestCount;
    }

    public double lambda() {
        return lambda;
    }

    public int edgeCount() {
        return edgeCount;
    }

    public double edgeMu() {
        return edgeMu;
    }

    public double originMu() {
        return originMu;
    }

    public double pHit() {
        return pHit;
    }

    public double netDelayMs() {
        return netDelayMs;
    }

    public long seed() {
        return seed;
    }

    public int warmup() {
        return warmup;
    }

    /** Вероятность промаха q = 1 - P_hit. */
    public double missProbability() {
        return 1.0 - pHit;
    }

    /** Интенсивность потока, поступающего на один edge-сервер, 1/с. */
    public double edgeArrivalRate() {
        return lambda / edgeCount;
    }

    /** Интенсивность потока промахов, поступающего на origin, 1/с. */
    public double originArrivalRate() {
        return lambda * missProbability();
    }

    /** Загрузка одного edge-сервера rho_e = lambda_e / mu_e. */
    public double edgeLoad() {
        return edgeArrivalRate() / edgeMu;
    }

    /** Загрузка origin-сервера rho_o = lambda_o / mu_o. */
    public double originLoad() {
        return originArrivalRate() / originMu;
    }

    /** Возвращает копию конфигурации с другой вероятностью попадания в кэш. */
    public ModelConfig withHitProbability(double newPHit) {
        return new ModelConfig(requestCount, lambda, edgeCount, edgeMu, originMu,
                newPHit, netDelayMs, seed, warmup);
    }

    /** Возвращает копию конфигурации с другим начальным состоянием датчика. */
    public ModelConfig withSeed(long newSeed) {
        return new ModelConfig(requestCount, lambda, edgeCount, edgeMu, originMu,
                pHit, netDelayMs, newSeed, warmup);
    }

    @Override
    public String toString() {
        return String.format(
                "N=%d, lambda=%.0f, m=%d, mu_e=%.0f, mu_o=%.0f, P_hit=%.2f, "
                        + "t_net=%.1f мс, seed=%d",
                requestCount, lambda, edgeCount, edgeMu, originMu, pHit, netDelayMs, seed);
    }
}
