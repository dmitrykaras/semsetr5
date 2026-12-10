package ru.pgups.cdn;

/**
 * Событие имитационной модели.
 *
 * <p>События хранятся в очереди с приоритетом по времени наступления. Типы событий
 * отражают жизненный цикл запроса в CDN: приход в сеть, окончание обслуживания
 * на edge-сервере, приход на origin, окончание обслуживания на origin и возврат
 * ответа клиенту.</p>
 */
public final class Event implements Comparable<Event> {

    /** Типы событий модели. */
    public enum Type {
        /** Запрос поступил в CDN и назначен edge-серверу. */
        ARRIVAL,
        /** Edge-сервер закончил обслуживание запроса. */
        EDGE_DONE,
        /** Запрос (промах) дошёл до origin-сервера. */
        ORIGIN_ARRIVE,
        /** Origin-сервер закончил обслуживание запроса. */
        ORIGIN_DONE,
        /** Ответ вернулся на edge-сервер, запрос обслужен полностью. */
        RESPONSE
    }

    private final double time;
    private final Type type;
    private final int requestId;

    public Event(double time, Type type, int requestId) {
        this.time = time;
        this.type = type;
        this.requestId = requestId;
    }

    public double time() {
        return time;
    }

    public Type type() {
        return type;
    }

    public int requestId() {
        return requestId;
    }

    @Override
    public int compareTo(Event other) {
        int byTime = Double.compare(time, other.time);
        if (byTime != 0) {
            return byTime;
        }
        // При совпадении моментов времени события обрабатываются в фиксированном
        // порядке, чтобы результат не зависел от реализации очереди с приоритетом.
        return Integer.compare(type.ordinal(), other.type.ordinal());
    }
}
