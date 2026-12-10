package ru.pgups.cdn;

import java.util.PriorityQueue;
import java.util.Random;

/**
 * Событийно-ориентированная имитационная модель CDN с динамическим кэшированием.
 *
 * <p>Модель реализует разомкнутую сеть массового обслуживания: входной пуассоновский
 * поток запросов с интенсивностью lambda распределяется между edge-серверами
 * (каждый — СМО M/M/1), при промахе запрос дополнительно обслуживается на
 * origin-сервере (СМО M/M/1) и дважды проходит участок сети edge–origin.</p>
 */
public final class Simulator {

    private final ModelConfig cfg;
    private final Random random;

    private final Server[] edges;
    private final Server origin;

    /** Календарь событий: очередь с приоритетом по времени наступления. */
    private final PriorityQueue<Event> calendar = new PriorityQueue<>();

    private final double[] arrivalTime;
    private final double[] responseMs;
    private final boolean[] miss;
    private final int[] edgeIndex;

    private double now;
    private long hits;
    private long misses;

    public Simulator(ModelConfig cfg) {
        this.cfg = cfg;
        this.random = new Random(cfg.seed());

        int n = cfg.requestCount();
        this.arrivalTime = new double[n];
        this.responseMs = new double[n];
        this.miss = new boolean[n];
        this.edgeIndex = new int[n];

        this.edges = new Server[cfg.edgeCount()];
        for (int i = 0; i < edges.length; i++) {
            edges[i] = new Server("Edge-" + (i + 1), cfg.edgeMu(), Event.Type.EDGE_DONE);
        }
        this.origin = new Server("Origin", cfg.originMu(), Event.Type.ORIGIN_DONE);

        // Моменты прихода запросов: пуассоновский поток (сумма экспоненциальных интервалов).
        double t = 0.0;
        for (int id = 0; id < n; id++) {
            t += exponential(cfg.lambda());
            calendar.add(new Event(t, Event.Type.ARRIVAL, id));
        }
    }

    /** Выполняет моделирование до опустошения календаря событий. */
    public SimResult run() {
        while (!calendar.isEmpty()) {
            Event event = calendar.poll();
            now = Math.max(now, event.time());
            int id = event.requestId();
            switch (event.type()) {
                case ARRIVAL -> onArrival(id);
                case EDGE_DONE -> onEdgeDone(id);
                case ORIGIN_ARRIVE -> onOriginArrive(id);
                case ORIGIN_DONE -> onOriginDone(id);
                case RESPONSE -> onResponse(id);
            }
        }
        return collect();
    }

    /** Поступление нового запроса в CDN. */
    private void onArrival(int id) {
        int index = random.nextInt(edges.length);
        Server edge = edges[index];
        edge.touch(now);
        edgeIndex[id] = index;
        arrivalTime[id] = now;
        miss[id] = random.nextDouble() < cfg.missProbability();
        if (edge.isBusy()) {
            edge.enqueue(id);
        } else {
            startService(edge, id);
        }
    }

    /** Edge-сервер закончил обслуживание: ответ клиенту или передача на origin. */
    private void onEdgeDone(int id) {
        Server edge = edges[edgeIndex[id]];
        edge.touch(now);
        edge.complete(edge.currentService());
        int next = edge.poll();
        if (next >= 0) {
            startService(edge, next);
        } else {
            edge.setBusy(false);
        }
        if (miss[id]) {
            misses++;
            calendar.add(new Event(now + cfg.netDelayMs() / 1000.0,
                    Event.Type.ORIGIN_ARRIVE, id));
        } else {
            hits++;
            calendar.add(new Event(now, Event.Type.RESPONSE, id));
        }
    }

    /** Запрос (промах) дошёл до origin-сервера. */
    private void onOriginArrive(int id) {
        origin.touch(now);
        if (origin.isBusy()) {
            origin.enqueue(id);
        } else {
            startService(origin, id);
        }
    }

    /** Origin-сервер закончил обслуживание: ответ уходит обратно на edge. */
    private void onOriginDone(int id) {
        origin.touch(now);
        origin.complete(origin.currentService());
        int next = origin.poll();
        if (next >= 0) {
            startService(origin, next);
        } else {
            origin.setBusy(false);
        }
        calendar.add(new Event(now + cfg.netDelayMs() / 1000.0, Event.Type.RESPONSE, id));
    }

    /** Ответ вернулся на edge-сервер и передан клиенту: фиксируется время отклика. */
    private void onResponse(int id) {
        responseMs[id] = (now - arrivalTime[id]) * 1000.0;
    }

    /** Запускает обслуживание запроса на узле и планирует событие завершения. */
    private void startService(Server server, int id) {
        double serviceTime = exponential(server.mu());
        server.setBusy(true);
        server.setCurrentService(serviceTime);
        calendar.add(new Event(now + serviceTime, server.doneEventType(), id));
    }

    /** Средняя по всем edge-серверам загрузка за время [0; t]. */
    private double averageEdgeUtilization(double t) {
        double sum = 0.0;
        for (Server edge : edges) {
            sum += edge.utilization(t);
        }
        return sum / edges.length;
    }

    /** Среднее по всем edge-серверам число запросов в системе. */
    private double averageEdgeInSystem(double t) {
        double sum = 0.0;
        for (Server edge : edges) {
            sum += edge.averageInSystem(t);
        }
        return sum / edges.length;
    }

    /** Максимальная длина очереди по всем edge-серверам. */
    private int maxEdgeQueue() {
        int max = 0;
        for (Server edge : edges) {
            max = Math.max(max, edge.maxQueue());
        }
        return max;
    }

    /** Экспоненциально распределённая случайная величина с параметром rate. */
    private double exponential(double rate) {
        return -Math.log(1.0 - random.nextDouble()) / rate;
    }

    /** Сбор и обработка статистики по завершённому прогону. */
    private SimResult collect() {
        double elapsed = now;
        for (Server edge : edges) {
            edge.touch(elapsed);
        }
        origin.touch(elapsed);
        origin.setBusy(false);

        int from = cfg.warmup();
        int n = cfg.requestCount() - from;
        double[] sample = new double[n];
        System.arraycopy(responseMs, from, sample, 0, n);

        double[] stats = new double[8];
        stats[0] = mean(sample);
        stats[1] = sd(sample, stats[0]);
        double[] sorted = sample.clone();
        java.util.Arrays.sort(sorted);
        stats[2] = sorted[0];
        stats[3] = sorted[n - 1];
        stats[4] = percentile(sorted, 50.0);
        stats[5] = percentile(sorted, 95.0);
        stats[6] = percentile(sorted, 99.0);
        stats[7] = 1.96 * stats[1] / Math.sqrt(n);

        long total = hits + misses;
        double missRatio = total == 0 ? 0.0 : (double) misses / total;

        return new SimResult(cfg, responseMs, n, hits, misses, stats,
                origin.utilization(elapsed), origin.averageInSystem(elapsed),
                origin.averageWaiting(elapsed), origin.maxQueue(),
                averageEdgeUtilization(elapsed), averageEdgeInSystem(elapsed),
                maxEdgeQueue(), misses / elapsed, missRatio, elapsed);
    }

    private static double mean(double[] values) {
        double sum = 0.0;
        for (double v : values) {
            sum += v;
        }
        return sum / values.length;
    }

    private static double sd(double[] values, double mean) {
        double sum = 0.0;
        for (double v : values) {
            double d = v - mean;
            sum += d * d;
        }
        return Math.sqrt(sum / (values.length - 1));
    }

    /** Квантиль уровня p (в процентах) по уже отсортированному массиву. */
    private static double percentile(double[] sorted, double p) {
        int index = (int) Math.round(p / 100.0 * (sorted.length - 1));
        return sorted[Math.min(index, sorted.length - 1)];
    }
}
