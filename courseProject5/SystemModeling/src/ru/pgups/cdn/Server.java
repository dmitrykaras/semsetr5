package ru.pgups.cdn;

import java.util.ArrayDeque;
import java.util.Deque;

/**
 * Узел системы массового обслуживания M/M/1 с накопителем неограниченной ёмкости
 * и дисциплиной обслуживания FIFO.
 *
 * <p>Класс хранит очередь ожидающих запросов и собирает статистику: время занятости,
 * среднее число запросов в системе и в очереди, максимальную длину очереди.</p>
 */
public final class Server {

    private final String name;
    private final double mu;
    private final Event.Type doneEventType;

    private final Deque<Integer> waiting = new ArrayDeque<>();
    private boolean busy;

    /** Длительность обслуживания запроса, находящегося на сервере, с. */
    private double currentService;
    /** Суммарное время занятости сервера, с. */
    private double busyTime;
    /** Интеграл числа запросов в системе по времени. */
    private double areaInSystem;
    /** Интеграл длины очереди ожидания по времени. */
    private double areaWaiting;
    /** Момент последнего обновления интегралов. */
    private double lastTouch;
    /** Максимальная наблюдавшаяся длина очереди ожидания. */
    private int maxQueue;
    /** Число обслуженных запросов. */
    private long served;

    public Server(String name, double mu, Event.Type doneEventType) {
        this.name = name;
        this.mu = mu;
        this.doneEventType = doneEventType;
    }

    public String name() {
        return name;
    }

    public double mu() {
        return mu;
    }

    public Event.Type doneEventType() {
        return doneEventType;
    }

    public boolean isBusy() {
        return busy;
    }

    public void setBusy(boolean busy) {
        this.busy = busy;
    }

    public int queueLength() {
        return waiting.size();
    }

    public int inSystem() {
        return waiting.size() + (busy ? 1 : 0);
    }

    public long served() {
        return served;
    }

    public double currentService() {
        return currentService;
    }

    public void setCurrentService(double currentService) {
        this.currentService = currentService;
    }

    public int maxQueue() {
        return maxQueue;
    }

    public double busyTime() {
        return busyTime;
    }

    /**
     * Фиксирует состояние узла на момент времени t: накапливает интегралы числа
     * запросов в системе и в очереди. Вызывается перед любым изменением состояния
     * и в конце моделирования.
     */
    public void touch(double t) {
        double dt = t - lastTouch;
        if (dt > 0) {
            areaInSystem += inSystem() * dt;
            areaWaiting += waiting.size() * dt;
            lastTouch = t;
        }
    }

    /** Ставит запрос в очередь ожидания. */
    public void enqueue(int requestId) {
        waiting.addLast(requestId);
        if (waiting.size() > maxQueue) {
            maxQueue = waiting.size();
        }
    }

    /** Извлекает из очереди первый по порядку запрос или -1, если очередь пуста. */
    public int poll() {
        Integer id = waiting.pollFirst();
        return id == null ? -1 : id;
    }

    /** Регистрирует завершение обслуживания запроса. */
    public void complete(double serviceTime) {
        served++;
        busyTime += serviceTime;
    }

    /** Среднее число запросов в системе за время [0; t]. */
    public double averageInSystem(double t) {
        return t > 0 ? areaInSystem / t : 0.0;
    }

    /** Средняя длина очереди ожидания за время [0; t]. */
    public double averageWaiting(double t) {
        return t > 0 ? areaWaiting / t : 0.0;
    }

    /** Коэффициент загрузки сервера за время [0; t]. */
    public double utilization(double t) {
        return t > 0 ? busyTime / t : 0.0;
    }
}
