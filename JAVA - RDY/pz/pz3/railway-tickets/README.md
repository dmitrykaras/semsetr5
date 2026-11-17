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
