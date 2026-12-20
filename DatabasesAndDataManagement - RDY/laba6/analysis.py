import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

pd.set_option("display.width", 200)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

#1-2. Загрузка
df = pd.read_csv("railway_tickets.csv")
print("Размер:", df.shape)
print(df.head())

#3. Исследование структуры
df.info()
print(df.isna().sum())
print("Полных дубликатов:", df.duplicated().sum())
=
price_num = pd.to_numeric(df["price_rub"], errors="coerce")
print("Нечисловых значений цены:", (price_num.isna() & df["price_rub"].notna()).sum())
print("Отрицательных цен:", (price_num < 0).sum())
print("Возраст вне [0; 100]:", (~df["passenger_age"].dropna().between(0, 100)).sum())

#4. Предварительная обработка
df = df.drop_duplicates()
df["price_rub"] = pd.to_numeric(df["price_rub"], errors="coerce")
df["sale_date"] = pd.to_datetime(df["sale_date"])
df.loc[df["price_rub"] <= 0, "price_rub"] = np.nan
df.loc[~df["passenger_age"].between(0, 100), "passenger_age"] = np.nan
for c in ["departure", "arrival", "train_type", "car_class", "payment_method", "channel"]:
    df[c] = df[c].astype("category")

df["passenger_age"] = df["passenger_age"].fillna(df["passenger_age"].median())
df["payment_method"] = df["payment_method"].cat.add_categories("Не указан").fillna("Не указан")
# цена: медиана по группе (тип поезда + класс вагона), строки без цены после этого удалять не нужно
df["price_rub"] = df["price_rub"].fillna(
    df.groupby(["train_type", "car_class"], observed=True)["price_rub"].transform("median"))
df["month"] = df["sale_date"].dt.month
df["price_per_km"] = df["price_rub"] / df["distance_km"]
print("После очистки:", df.shape, "| пропусков:", int(df.isna().sum().sum()))

#5. Фильтрация, группировка, агрегирование, сортировка
spb_msk = df[(df["departure"] == "Санкт-Петербург") & (df["arrival"] == "Москва")]
print("Билетов СПб-Москва:", len(spb_msk))
print(df[df["price_rub"] > 10_000].shape[0], "билетов дороже 10 000 руб.")
t_train = (df.groupby("train_type", observed=True)
             .agg(tickets=("ticket_id", "count"), mean_price=("price_rub", "mean"),
                  revenue=("price_rub", "sum"))
             .sort_values("revenue", ascending=False))
print(t_train)

#6. Статистические характеристики
stats = df[["price_rub", "passenger_age", "distance_km"]].describe().T
stats["median"] = df[["price_rub", "passenger_age", "distance_km"]].median()
stats["skew"] = df[["price_rub", "passenger_age", "distance_km"]].skew()
print(stats)
print(df[["price_rub", "passenger_age", "distance_km"]].corr())

#7. Аналитические запросы
# Запрос 1: выручка по классам вагона и типам поездов
q1 = df.pivot_table(index="car_class", columns="train_type", values="price_rub",
                    aggfunc="sum", observed=True) / 1e6
print(q1)
# Запрос 2: ТОП-5 маршрутов по выручке
df["route"] = df["departure"].astype(str) + " — " + df["arrival"].astype(str)
q2 = (df.groupby("route")
        .agg(tickets=("ticket_id", "count"), revenue=("price_rub", "sum"), avg_price=("price_rub", "mean"))
        .sort_values("revenue", ascending=False).head(5))
print(q2)
# Запрос 3: помесячная динамика продаж и средней цены за километр
q3 = df.groupby("month").agg(tickets=("ticket_id", "count"),
                             revenue=("price_rub", "sum"),
                             price_per_km=("price_per_km", "mean"))
print(q3)
# Запрос 4: структура каналов продаж и способов оплаты
q4 = pd.crosstab(df["channel"], df["payment_method"], normalize="index") * 100
print(q4)

#8. Графики
plt.rcParams.update({"font.size": 11, "axes.grid": True, "grid.alpha": .3})
fig, ax = plt.subplots(figsize=(7, 4))
ax.hist(df["price_rub"].clip(upper=df["price_rub"].quantile(.99)), bins=60, color="#4C78A8")
ax.set(title="Распределение стоимости билета", xlabel="Цена, руб.", ylabel="Число билетов")
fig.tight_layout(); fig.savefig("img/hist_price.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 4))
(t_train["revenue"] / 1e6).plot.bar(ax=ax, color="#F58518", rot=0)
ax.set(title="Выручка по типам поездов", xlabel="", ylabel="млн руб.")
fig.tight_layout(); fig.savefig("img/bar_train.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 4))
q3["revenue"].div(1e6).plot(ax=ax, marker="o", color="#54A24B")
ax.set(title="Выручка по месяцам 2025 г.", xlabel="Месяц", ylabel="млн руб.", xticks=range(1, 13))
fig.tight_layout(); fig.savefig("img/line_month.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(7, 4))
df.boxplot(column="price_per_km", by="car_class", ax=ax, showfliers=False)
ax.set(title="Цена за километр по классам вагона", xlabel="", ylabel="руб./км")
plt.suptitle("")
fig.tight_layout(); fig.savefig("img/box_class.png", dpi=150); plt.close()

# сохраняем таблицы для отчёта
t_train.to_pickle("t_train.pkl"); stats.to_pickle("stats.pkl"); q1.to_pickle("q1.pkl")
q2.to_pickle("q2.pkl"); q3.to_pickle("q3.pkl"); q4.to_pickle("q4.pkl")
