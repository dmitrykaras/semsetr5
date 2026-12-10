# Источник: Open-Meteo Historical Weather API (https://open-meteo.com/).

import json
import os
import sqlite3
import urllib.request

from PIL import Image, ImageDraw, ImageFont

# Параметры сбора
LATITUDE = 59.9343 # широта Санкт-Петербурга
LONGITUDE = 30.3351 # долгота Санкт-Петербурга
START_DATE = "2024-01-01"
END_DATE = "2025-12-31"
DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "wind_speed_10m_max",
    "weather_code",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_JSON = os.path.join(BASE_DIR, "weather_raw.json")
DB_PATH = os.path.join(BASE_DIR, "weather_spb.db")
CSV_PATH = os.path.join(BASE_DIR, "weather_spb.csv")
CHART_PATH = os.path.join(BASE_DIR, "monthly_temp.png")
CSV_HEADER = ["obs_date", "year", "month", "temp_max", "temp_min",
              "temp_mean", "precipitation", "wind_max", "weather_code"]

URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    f"?latitude={LATITUDE}&longitude={LONGITUDE}"
    f"&start_date={START_DATE}&end_date={END_DATE}"
    f"&daily={','.join(DAILY_VARS)}&timezone=Europe%2FMoscow"
)


# Получение данных из сервиса
def fetch_data(url, attempts=3):
    """Загружает JSON-ответ сервиса, сохраняет исходную копию на диск"""
    last_error = None
    for _ in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                raw = response.read().decode("utf-8")
            data = json.loads(raw)
            with open(RAW_JSON, "w", encoding="utf-8") as f:
                f.write(raw)
            return data
        except Exception as error:          # повтор при сетевом сбое
            last_error = error
    raise RuntimeError(f"Не удалось получить данные: {last_error}")


# Очистка и приведение к структурированному виду
def clean_data(payload):
    """Преобразует ответ сервиса в список записей и отбрасывает некорректные"""
    daily = payload["daily"]
    dates = daily["time"]
    columns = [daily[var] for var in DAILY_VARS]

    records, dropped = [], 0
    for i, date in enumerate(dates):
        tmax, tmin, tmean, precip, wind, code = (col[i] for col in columns)
        # пропуски и грубые выбросы отбрасываются
        if None in (tmax, tmin, tmean, precip, wind, code):
            dropped += 1
            continue
        if not (-60 <= tmin <= tmax <= 50) or not (tmin <= tmean <= tmax):
            dropped += 1
            continue
        year, month = int(date[:4]), int(date[5:7])
        records.append(
            (
                date, year, month,
                round(float(tmax), 1), round(float(tmin), 1),
                round(float(tmean), 1), round(float(precip), 1),
                round(float(wind), 1), int(code),
            )
        )
    # контроль дублей по дате, записи упорядочены по возрастанию даты
    unique = {r[0]: r for r in records}
    return [unique[d] for d in sorted(unique)], dropped


# Организация хранения (SQLite)
def save_to_sqlite(records):
    """Создаёт таблицу weather_daily, заполняет её и выгружает копию в CSV"""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE weather_daily (
            obs_date     TEXT    PRIMARY KEY, -- дата наблюдения, ISO 8601
            year         INTEGER NOT NULL,
            month        INTEGER NOT NULL,
            temp_max     REAL    NOT NULL, -- °C
            temp_min     REAL    NOT NULL, -- °C
            temp_mean    REAL    NOT NULL, -- °C
            precipitation REAL   NOT NULL, -- мм
            wind_max     REAL    NOT NULL, -- км/ч
            weather_code INTEGER NOT NULL -- код WMO
        )
        """
    )
    cursor.executemany(
        "INSERT INTO weather_daily VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", records
    )
    cursor.execute("CREATE INDEX idx_weather_month ON weather_daily (year, month)")
    connection.commit()

    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        f.write(",".join(CSV_HEADER) + "\n")
        for row in records:
            f.write(",".join(str(value) for value in row) + "\n")
    connection.close()


# Первичный анализ
def query(cursor, sql):
    cursor.execute(sql)
    return cursor.fetchall()


def analyze():
    """Выполняет аналитические SQL-запросы и печатает результаты"""
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    print("=== Общая характеристика набора ===")
    print(query(cursor, """
        SELECT COUNT(*) AS days, MIN(obs_date), MAX(obs_date),
               ROUND(AVG(temp_mean), 1), MIN(temp_min), MAX(temp_max),
               ROUND(SUM(precipitation), 1), ROUND(AVG(wind_max), 1)
        FROM weather_daily
    """)[0])

    print("\n=== Средняя температура по месяцам ===")
    for row in query(cursor, """
        SELECT year, month, ROUND(AVG(temp_mean), 1), ROUND(SUM(precipitation), 1)
        FROM weather_daily GROUP BY year, month ORDER BY year, month
    """):
        print(row)

    print("\n=== Средняя температура по сезонам (2024-2025) ===")
    for row in query(cursor, """
        SELECT CASE month
                 WHEN 12 THEN 'зима' WHEN 1 THEN 'зима' WHEN 2 THEN 'зима'
                 WHEN 3 THEN 'весна' WHEN 4 THEN 'весна' WHEN 5 THEN 'весна'
                 WHEN 6 THEN 'лето' WHEN 7 THEN 'лето' WHEN 8 THEN 'лето'
                 ELSE 'осень' END AS season,
               ROUND(AVG(temp_mean), 1), ROUND(AVG(precipitation), 1)
        FROM weather_daily GROUP BY season
        ORDER BY MIN(CASE month WHEN 12 THEN 1 ELSE month END)
    """):
        print(row)

    print("\n=== Экстремальные дни ===")
    print("самые тёплые:", query(cursor, """
        SELECT obs_date, temp_mean FROM weather_daily
        ORDER BY temp_mean DESC LIMIT 3
    """))
    print("самые холодные:", query(cursor, """
        SELECT obs_date, temp_mean FROM weather_daily
        ORDER BY temp_mean ASC LIMIT 3
    """))
    print("максимум осадков:", query(cursor, """
        SELECT obs_date, precipitation FROM weather_daily
        ORDER BY precipitation DESC LIMIT 3
    """))
    print("максимум температуры:", query(cursor, """
        SELECT obs_date, temp_max FROM weather_daily
        ORDER BY temp_max DESC LIMIT 3
    """))

    print("\n=== Повторяемость по группам погоды (код WMO) ===")
    total = query(cursor, "SELECT COUNT(*) FROM weather_daily")[0][0]
    for row in query(cursor, """
        SELECT CASE
                 WHEN weather_code = 0 THEN 'ясно'
                 WHEN weather_code IN (1, 2, 3) THEN 'облачно'
                 WHEN weather_code IN (45, 48) THEN 'туман'
                 WHEN weather_code BETWEEN 51 AND 67 THEN 'дождь'
                 WHEN weather_code BETWEEN 71 AND 77 THEN 'снег'
                 WHEN weather_code BETWEEN 80 AND 82 THEN 'ливень'
                 WHEN weather_code BETWEEN 85 AND 86 THEN 'снегопад'
                 WHEN weather_code >= 95 THEN 'гроза'
                 ELSE 'прочее' END AS grp,
               COUNT(*)
        FROM weather_daily GROUP BY grp ORDER BY COUNT(*) DESC
    """):
        print(row[0], row[1], round(100.0 * row[1] / total, 1))

    print("\n=== Сравнение по годам ===")
    for row in query(cursor, """
        SELECT year, ROUND(AVG(temp_mean), 1), MIN(temp_min), MAX(temp_max),
               ROUND(SUM(precipitation), 1), COUNT(*)
        FROM weather_daily GROUP BY year ORDER BY year
    """):
        print(row)

    print("\n=== Распределение суточных температур ===")
    for row in query(cursor, """
        SELECT CASE
                 WHEN temp_mean < -20 THEN 'ниже -20'
                 WHEN temp_mean < -10 THEN '-20..-10'
                 WHEN temp_mean < 0   THEN '-10..0'
                 WHEN temp_mean < 10  THEN '0..10'
                 WHEN temp_mean < 20  THEN '10..20'
                 ELSE '20 и выше' END AS t_range,
               COUNT(*)
        FROM weather_daily GROUP BY t_range ORDER BY MIN(temp_mean)
    """):
        print(row[0], row[1], round(100.0 * row[1] / total, 1))

    print("\n=== Морозные, жаркие и дождливые дни ===")
    print(query(cursor, """
        SELECT SUM(temp_max < 0), SUM(temp_max >= 25), SUM(precipitation >= 1.0),
               SUM(precipitation = 0)
        FROM weather_daily
    """)[0])

    print("\n=== Связь ветра и осадков ===")
    print(query(cursor, """
        SELECT ROUND(AVG(CASE WHEN precipitation > 0
                              THEN wind_max END), 1) AS wind_wet,
               ROUND(AVG(CASE WHEN precipitation = 0
                              THEN wind_max END), 1) AS wind_dry
        FROM weather_daily
    """)[0])

    print("\n=== Градусо-сутки отопительного периода (база 18 °C) ===")
    for row in query(cursor, """
        SELECT year,
               ROUND(SUM(CASE WHEN temp_mean < 18
                              THEN 18 - temp_mean ELSE 0 END), 1)
        FROM weather_daily GROUP BY year ORDER BY year
    """):
        print(row)

    print("\n=== Дни с переходом температуры через 0 °C ===")
    print(query(cursor, """
        SELECT SUM(CASE WHEN temp_min < 0 AND temp_max > 0 THEN 1 ELSE 0 END)
        FROM weather_daily
    """)[0])
    connection.close()


# Диаграмма по результатам анализа
def plot_monthly():
    """Строит столбчатую диаграмму средней температуры по месяцам"""
    months = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
              "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]
    connection = sqlite3.connect(DB_PATH)
    rows = connection.execute(
        "SELECT year, month, AVG(temp_mean) FROM weather_daily "
        "GROUP BY year, month ORDER BY year, month"
    ).fetchall()
    connection.close()
    values = {(year, month): value for year, month, value in rows}

    width, height = 1200, 620
    left, right, top, bottom = 90, 1150, 70, 540
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 26)
    label_font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 18)
    tick_font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 16)

    y_min, y_max, step = -25, 30, 5

    def y_coord(value):
        return bottom - (value - y_min) / (y_max - y_min) * (bottom - top)

    # горизонтальная сетка и подписи оси температур
    for value in range(y_min, y_max + 1, step):
        y = y_coord(value)
        draw.line([(left, y), (right, y)], fill=(225, 225, 225), width=1)
        draw.text((left - 10, y), f"{value}", font=tick_font,
                  fill="black", anchor="rm")
    draw.line([(left, top), (left, bottom)], fill="black", width=2)
    draw.line([(left, bottom), (right, bottom)], fill="black", width=2)

    group = (right - left) / 12
    bar_width = 26
    colors = {2024: (70, 110, 180), 2025: (220, 130, 60)}
    # попарно столбцы 2024 и 2025 годов внутри каждого месяца
    for index in range(12):
        center = left + group * index + group / 2
        for offset, year in ((-bar_width / 2 - 2, 2024), (bar_width / 2 + 2, 2025)):
            value = values[(year, index + 1)]
            x1 = center + offset - bar_width / 2
            x2 = center + offset + bar_width / 2
            y1, y2 = y_coord(value), y_coord(0)
            draw.rectangle([x1, min(y1, y2), x2, max(y1, y2)],
                           fill=colors[year], outline="black")
        draw.text((center, bottom + 8), months[index], font=tick_font,
                  fill="black", anchor="ma")

    draw.text((width / 2, 30),
              "Средняя суточная температура воздуха по месяцам, °C",
              font=title_font, fill="black", anchor="ma")
    draw.text((right, bottom + 58), "месяцы 2024 и 2025 гг.", font=label_font,
              fill=(80, 80, 80), anchor="ra")
    # легенда
    for index, year in enumerate((2024, 2025)):
        x = left + 10 + index * 120
        draw.rectangle([x, top + 4, x + 18, top + 22],
                       fill=colors[year], outline="black")
        draw.text((x + 26, top + 3), str(year), font=label_font, fill="black")

    image.save(CHART_PATH)
    print("\nДиаграмма сохранена:", CHART_PATH)


if __name__ == "__main__":
    payload = fetch_data(URL)
    data, removed = clean_data(payload)
    save_to_sqlite(data)
    print(f"Получено строк: {len(payload['daily']['time'])}, "
          f"отброшено при очистке: {removed}, сохранено: {len(data)}")
    analyze()
    plot_monthly()
