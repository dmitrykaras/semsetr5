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
--scenarios=a,b,c            только указанные сценарии (загрузка и размер выполняются всегда)
--out=bench-results.csv      файл результатов (дописывается)
--suite=true                 серийный режим: повторы, strict/relaxed, сам переключает контейнеры
--repeats=3                  число повторов в серийном режиме
--durabilities=strict,relaxed режимы фиксации в серийном режиме
```

Серийный режим запускает `docker compose stop/up` для нужного контейнера, чередует порядок
СУБД от повтора к повтору и пишет номер повтора в столбец `run`.

PostgreSQL: схема `bench` в базе `railway`; MongoDB: базы `railway_bench_a` и `railway_bench_b`.
Данные приложения бенчмарк не трогает.

### Результаты курсовой работы

```
bench-suite.csv   3 повтора x strict/relaxed x 1 тыс./10 тыс./100 тыс. заказов
bench-1m.csv      1 млн заказов, strict и relaxed
analysis/         analyze.py -> summary.csv/summary.md (медианы и разброс), checks.txt
report/           diagrams.py, charts.py, build.py — сборка отчёта .docx
run-bench.ps1     запуск без IntelliJ: -Mode suite | -Mode 1m
```

