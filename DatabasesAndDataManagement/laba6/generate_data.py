import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 250_000

routes = {  # (отправление, прибытие): расстояние, км
    ("Санкт-Петербург", "Москва"): 650, ("Москва", "Санкт-Петербург"): 650,
    ("Санкт-Петербург", "Петрозаводск"): 400, ("Санкт-Петербург", "Великий Новгород"): 190,
    ("Санкт-Петербург", "Псков"): 285, ("Москва", "Нижний Новгород"): 420,
    ("Москва", "Казань"): 820, ("Москва", "Екатеринбург"): 1800,
    ("Санкт-Петербург", "Мурманск"): 1450, ("Москва", "Воронеж"): 520,
}
keys = list(routes)
route_idx = rng.choice(len(keys), N, p=[.2, .2, .08, .08, .07, .1, .07, .05, .05, .1])
dep = [keys[i][0] for i in route_idx]
arr = [keys[i][1] for i in route_idx]
dist = np.array([routes[keys[i]] for i in route_idx])

train = rng.choice(["Сапсан", "Ласточка", "Скорый", "Пассажирский"], N, p=[.25, .2, .35, .2])
klass = rng.choice(["Сидячий", "Плацкарт", "Купе", "СВ"], N, p=[.35, .25, .3, .1])
age = np.clip(rng.normal(38, 15, N), 0, 90).round().astype(float)
dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, N), unit="D")
month = dates.month.values
season = 1 + 0.25 * np.isin(month, [6, 7, 8]) + 0.15 * np.isin(month, [12, 1])

k_train = pd.Series(train).map({"Сапсан": 2.6, "Ласточка": 1.9, "Скорый": 1.4, "Пассажирский": 1.0}).values
k_class = pd.Series(klass).map({"Сидячий": 0.9, "Плацкарт": 1.0, "Купе": 1.6, "СВ": 2.8}).values
price = dist * 2.2 * k_train * k_class * season * rng.lognormal(0, 0.12, N)
price = price.round(2)

df = pd.DataFrame({
    "ticket_id": np.arange(1, N + 1),
    "sale_date": dates.strftime("%Y-%m-%d"),
    "departure": dep, "arrival": arr, "distance_km": dist,
    "train_type": train, "car_class": klass,
    "passenger_age": age,
    "payment_method": rng.choice(["Карта", "Электронный кошелёк", "Наличные"], N, p=[.65, .2, .15]),
    "channel": rng.choice(["Сайт", "Мобильное приложение", "Касса"], N, p=[.3, .45, .25]),
    "price_rub": price,
})

# Внесение «грязи»: пропуски, некорректные значения, дубликаты, типы
df.loc[rng.choice(N, int(N * .02), replace=False), "passenger_age"] = np.nan
df.loc[rng.choice(N, int(N * .01), replace=False), "payment_method"] = np.nan
df.loc[rng.choice(N, int(N * .005), replace=False), "price_rub"] = np.nan
df.loc[rng.choice(N, 300, replace=False), "price_rub"] *= -1          # отрицательная цена
df.loc[rng.choice(N, 200, replace=False), "passenger_age"] = 150      # невозможный возраст
df["price_rub"] = df["price_rub"].astype(object)
bad = rng.choice(N, 150, replace=False)
df.loc[bad, "price_rub"] = "н/д"                                      # текст в числовом поле
df = pd.concat([df, df.sample(1200, random_state=1)], ignore_index=True)  # дубликаты
df = df.sample(frac=1, random_state=7).reset_index(drop=True)
df.to_csv("railway_tickets.csv", index=False, encoding="utf-8")
print(df.shape)
