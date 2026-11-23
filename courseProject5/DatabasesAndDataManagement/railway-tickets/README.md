# Продажа железнодорожных билетов (Spring Boot, Thymeleaf)

Практическая работа №2. Запуск: открыть проект в IntelliJ IDEA (File → Open → pom.xml),
запустить `RailwayTicketsApplication`, перейти на http://localhost:8080

| URL | Назначение |
|---|---|
| `/` | Главная |
| `/passengers`, `/passengers/new`, `/passengers/{id}/edit` | Пассажиры |
| `/cards`, `/cards/new`, `/cards/{id}/edit` | Карты пассажиров |
| `/tickets`, `/tickets/new?type=long\|suburban\|baggage`, `/tickets/{id}/edit?type=...` | Билеты |
| `/orders`, `/orders/new`, `/orders/{id}/edit` | Заказы |

## База данных (ПЗ №3)

Нужен PostgreSQL. Создайте базу и при необходимости поправьте логин/пароль в `application.properties`:

```sql
CREATE DATABASE railway;
```

Таблицы создаются автоматически (`spring.jpa.hibernate.ddl-auto=update`).

## MongoDB (курсовая работа)

```
docker compose up -d mongo      # MongoDB на localhost:27018
```

Запуск с профилем `mongo` (Active profiles: `mongo` в конфигурации запуска IntelliJ) создаёт индексы
и выполняет проверочный прогон `MongoSmokeRunner`. Без профиля приложение работает как раньше.

## Бенчмарк PostgreSQL и MongoDB

Класс `ru.pgups.railway.bench.BenchMain` (запускать БЕЗ веб-приложения, по одной БД за раз).
Параметры (Program arguments в IntelliJ):

```
--db=postgres|mongo          какая СУБД (mongo прогоняет схемы A и B)
--scales=1000,10000,100000   число заказов на каждом шаге
--durability=strict|relaxed  strict (по умолчанию): запись подтверждается после фиксации на диск в обеих СУБД
--out=bench-results.csv      файл результатов (дописывается)
```

PostgreSQL: схема `bench` в базе `railway`; MongoDB: базы `railway_bench_a` и `railway_bench_b`.
Данные приложения бенчмарк не трогает.
