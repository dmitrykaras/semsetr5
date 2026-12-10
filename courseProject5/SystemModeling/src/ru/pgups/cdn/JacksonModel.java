package ru.pgups.cdn;

/**
 * Аналитическая модель CDN в виде разомкнутой сети Джексона (3 edge-сервера + origin).
 *
 * <p>Каждый узел рассматривается как СМО M/M/1. Поток промахов получается
 * прореживанием пуассоновского входного потока (теорема Берка) и также является
 * пуассоновским, поэтому для сети справедлива теорема Джексона: стационарное
 * распределение числа заявок в узлах факторизуется, а среднее время пребывания
 * заявки в сети равно сумме средних времён пребывания в отдельных узлах с учётом
 * вероятностей посещения.</p>
 */
public final class JacksonModel {

    private final ModelConfig cfg;

    public JacksonModel(ModelConfig cfg) {
        this.cfg = cfg;
    }

    /** Среднее время пребывания запроса на edge-сервере (ожидание + обслуживание), мс. */
    public double edgeSojournMs() {
        return 1000.0 / (cfg.edgeMu() - cfg.edgeArrivalRate());
    }

    /** Среднее время пребывания промаха на origin-сервере, мс (бесконечность при rho >= 1). */
    public double originSojournMs() {
        double denom = cfg.originMu() - cfg.originArrivalRate();
        return denom <= 0.0 ? Double.POSITIVE_INFINITY : 1000.0 / denom;
    }

    /** Среднее время отклика системы, мс. */
    public double meanResponseMs() {
        double origin = originSojournMs();
        if (Double.isInfinite(origin)) {
            return Double.POSITIVE_INFINITY;
        }
        return edgeSojournMs() + cfg.missProbability() * (origin + 2.0 * cfg.netDelayMs());
    }

    /** Среднее число запросов в системе на одном edge-сервере. */
    public double edgeMeanInSystem() {
        double rho = cfg.edgeLoad();
        return rho / (1.0 - rho);
    }

    /** Среднее число запросов на origin (бесконечность при rho >= 1). */
    public double originMeanInSystem() {
        double rho = cfg.originLoad();
        return rho >= 1.0 ? Double.POSITIVE_INFINITY : rho / (1.0 - rho);
    }

    /** Среднее число запросов во всей сети. */
    public double networkMeanInSystem() {
        return cfg.edgeCount() * edgeMeanInSystem() + originMeanInSystem();
    }

    /** Пропускная способность origin, запросов/с. */
    public double originCapacity() {
        return cfg.originMu();
    }
}
