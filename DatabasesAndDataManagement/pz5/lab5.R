# ============================================================================
# Практическая работа №5
# Тема: «Обработка больших данных в системе R»
# Набор данных: nycflights13::flights (рейсы из Нью-Йорка, 2013 г.)
#
# Установка необходимых пакетов (выполняется один раз):
# install.packages(c("dplyr", "tidyr", "ggplot2", "nycflights13", "scales"),
#                  type = "binary")
# ============================================================================

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(ggplot2)
  library(nycflights13)
  library(scales)
})

# При запуске из командной строки (Rscript lab5.R) рабочей папкой делается
# папка самого скрипта, чтобы папка results/ всегда создавалась рядом с ним.
if (!interactive()) {
  .args <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
  if (length(.args) == 1L) {
    setwd(dirname(normalizePath(sub("^--file=", "", .args))))
  }
}

set.seed(123)
dir.create("results", showWarnings = FALSE)

out_con <- file("results/r_output.txt", open = "wt", encoding = "UTF-8")
sink(out_con, split = TRUE)

cat("====================================================================\n")
cat("  ПРАКТИЧЕСКАЯ РАБОТА №5. ОБРАБОТКА БОЛЬШИХ ДАННЫХ В СИСТЕМЕ R\n")
cat("  Набор данных: nycflights13::flights\n")
cat("====================================================================\n\n")

# ----------------------------------------------------------------------------
# 1. ОБЩАЯ ИНФОРМАЦИЯ О НАБОРЕ ДАННЫХ
# ----------------------------------------------------------------------------
cat("===== 1. ОБЩАЯ ИНФОРМАЦИЯ О НАБОРЕ ДАННЫХ =====\n")
cat("Размерность: ", nrow(flights), " строк x ", ncol(flights), " столбцов\n\n", sep = "")
cat("Структура набора данных:\n")
glimpse(flights)

cat("\nТипы признаков:\n")
types <- data.frame(
  Переменная = names(flights),
  Тип = vapply(flights, function(x) class(x)[1], character(1)),
  row.names = NULL
)
print(types)
write.csv(types, "results/tab_types.csv", row.names = FALSE, fileEncoding = "UTF-8")

cat("\nПервые 5 строк:\n")
print(head(flights, 5))

# ----------------------------------------------------------------------------
# 2. КАЧЕСТВО ДАННЫХ: ПРОПУСКИ, ДУБЛИКАТЫ, НЕКОРРЕКТНЫЕ ЗНАЧЕНИЯ
# ----------------------------------------------------------------------------
cat("\n\n===== 2. КАЧЕСТВО ДАННЫХ =====\n")

na_count <- colSums(is.na(flights))
na_tbl <- data.frame(
  Переменная = names(flights),
  Пропусков = as.integer(na_count),
  Доля_проц = round(100 * na_count / nrow(flights), 2),
  row.names = NULL
) |>
  filter(Пропусков > 0) |>
  arrange(desc(Пропусков))
cat("\nПропущенные значения:\n")
print(na_tbl)
write.csv(na_tbl, "results/tab_na.csv", row.names = FALSE, fileEncoding = "UTF-8")

cat("\nВсего пропущенных ячеек: ", sum(is.na(flights)), "\n", sep = "")
cat("Число полных дубликатов строк: ", sum(duplicated(flights)), "\n", sep = "")

cat("\nПроверка потенциально некорректных значений:\n")
cat("  dep_time == 2400 (сутки должны начинаться с 0): ",
    sum(flights$dep_time == 2400, na.rm = TRUE), "\n", sep = "")
cat("  arr_time == 2400: ",
    sum(flights$arr_time == 2400, na.rm = TRUE), "\n", sep = "")
cat("  рейсов с отрицательным air_time: ",
    sum(flights$air_time < 0, na.rm = TRUE), "\n", sep = "")
cat("  рейсов с air_time == 0: ",
    sum(flights$air_time == 0, na.rm = TRUE), "\n", sep = "")

speed_check <- flights |>
  filter(!is.na(air_time), air_time > 0) |>
  mutate(speed_mph = distance / (air_time / 60))

cat("\nРаспределение расчётной скорости (миль/ч):\n")
print(summary(speed_check$speed_mph))
cat("  рейсов со скоростью < 100 миль/ч: ", sum(speed_check$speed_mph < 100), "\n", sep = "")
cat("  рейсов со скоростью > 600 миль/ч: ", sum(speed_check$speed_mph > 600), "\n", sep = "")
cat("  доля аномалий по скорости, %: ",
    round(100 * mean(speed_check$speed_mph < 100 | speed_check$speed_mph > 600), 3), "\n", sep = "")

# ----------------------------------------------------------------------------
# 3. ПРЕДВАРИТЕЛЬНАЯ ОБРАБОТКА ДАННЫХ
# ----------------------------------------------------------------------------
cat("\n\n===== 3. ПРЕДВАРИТЕЛЬНАЯ ОБРАБОТКА =====\n")

month_ru <- c("Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
              "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь")

flights_clean <- flights |>
  mutate(
    date           = as.Date(sprintf("%d-%02d-%02d", year, month, day)),
    sched_dep_hour = sched_dep_time %/% 100,
    dep_time       = if_else(dep_time == 2400L, 0L, dep_time),
    arr_time       = if_else(arr_time == 2400L, 0L, arr_time),
    speed_mph      = distance / (air_time / 60),
    route          = paste(origin, dest, sep = "-"),
    month_name     = factor(month_ru[month], levels = month_ru),
    is_weekend     = as.POSIXlt(date)$wday %in% c(0, 6)
  ) |>
  filter(!is.na(dep_delay), !is.na(arr_delay), !is.na(air_time)) |>
  filter(speed_mph >= 100, speed_mph <= 600) |>
  mutate(
    carrier = factor(carrier),
    origin  = factor(origin),
    dest    = factor(dest)
  )

cat("Строк до обработки:    ", nrow(flights), "\n", sep = "")
cat("Строк после обработки: ", nrow(flights_clean), "\n", sep = "")
cat("Удалено строк:         ", nrow(flights) - nrow(flights_clean),
    " (", round(100 * (nrow(flights) - nrow(flights_clean)) / nrow(flights), 2), " %)\n", sep = "")
cat("Осталось пропусков:    ", sum(is.na(flights_clean)), "\n", sep = "")

cat("\nКонтроль диапазона скорости после очистки:\n")
print(summary(flights_clean$speed_mph))

# ----------------------------------------------------------------------------
# 4. ФИЛЬТРАЦИЯ, ГРУППИРОВКА, АГРЕГИРОВАНИЕ, СОРТИРОВКА
# ----------------------------------------------------------------------------
cat("\n\n===== 4. ФИЛЬТРАЦИЯ, ГРУППИРОВКА, АГРЕГИРОВАНИЕ, СОРТИРОВКА =====\n")

# 4.1. Фильтрация: сильно задержанные рейсы в июле
cat("\n4.1. Рейсы июля 2013 г. с задержкой вылета более 60 минут\n")
july_delayed <- flights_clean |>
  filter(month == 7, dep_delay > 60) |>
  arrange(desc(dep_delay)) |>
  select(date, carrier, origin, dest, dep_delay, arr_delay)
cat("Количество таких рейсов: ", nrow(july_delayed), "\n", sep = "")
print(head(july_delayed, 10))
write.csv(head(july_delayed, 10), "results/tab_july_delayed.csv",
          row.names = FALSE, fileEncoding = "UTF-8")

# 4.2. Группировка и агрегирование по авиакомпаниям
cat("\n4.2. Показатели по авиакомпаниям\n")
by_carrier <- flights_clean |>
  inner_join(airlines, by = "carrier") |>
  group_by(Авиакомпания = name) |>
  summarise(
    Рейсов            = n(),
    Средняя_задержка  = round(mean(dep_delay), 1),
    Медиана           = median(dep_delay),
    Станд_отклонение  = round(sd(dep_delay), 1),
    Доля_опозданий_15 = round(100 * mean(dep_delay > 15), 1),
    .groups = "drop"
  ) |>
  arrange(desc(Средняя_задержка))
print(by_carrier, n = 20)
write.csv(by_carrier, "results/tab_by_carrier.csv", row.names = FALSE, fileEncoding = "UTF-8")

# 4.3. Доля отменённых рейсов (по исходным данным)
cat("\n4.3. Отмены рейсов по авиакомпаниям (исходные данные)\n")
cancel_by_carrier <- flights |>
  inner_join(airlines, by = "carrier") |>
  group_by(Код = carrier, Авиакомпания = name) |>
  summarise(
    Всего_рейсов = n(),
    Отменено     = sum(is.na(dep_delay)),
    Процент      = round(100 * mean(is.na(dep_delay)), 2),
    .groups = "drop"
  ) |>
  arrange(desc(Процент))
print(cancel_by_carrier, n = 20)
write.csv(cancel_by_carrier, "results/tab_cancel.csv", row.names = FALSE, fileEncoding = "UTF-8")

# 4.4. Средняя задержка по аэропортам и месяцам (сводная таблица)
cat("\n4.4. Средняя задержка прибытия по аэропортам вылета и месяцам, мин\n")
by_origin_month <- flights_clean |>
  group_by(month_name, origin) |>
  summarise(Средняя_задержка = mean(arr_delay), .groups = "drop") |>
  pivot_wider(names_from = origin, values_from = Средняя_задержка) |>
  mutate(across(where(is.numeric), ~ round(.x, 1))) |>
  arrange(month_name)
print(by_origin_month, n = 12)
write.csv(by_origin_month, "results/tab_origin_month.csv",
          row.names = FALSE, fileEncoding = "UTF-8")

# 4.5. Топ-10 направлений по числу рейсов
cat("\n4.5. Топ-10 направлений по числу рейсов\n")
city_ru <- c(ATL = "Атланта", ORD = "Чикаго", LAX = "Лос-Анджелес",
             BOS = "Бостон", MCO = "Орландо", CLT = "Шарлотт",
             SFO = "Сан-Франциско", FLL = "Форт-Лодердейл", MIA = "Майами",
             DCA = "Вашингтон")
top_dest <- flights_clean |>
  group_by(dest) |>
  summarise(
    Рейсов           = n(),
    Средняя_задержка = round(mean(arr_delay), 1),
    Медиана          = median(arr_delay),
    Ср_дистанция     = round(mean(distance)),
    .groups = "drop"
  ) |>
  arrange(desc(Рейсов)) |>
  head(10) |>
  left_join(airports |> select(faa, Аэропорт = name), by = c("dest" = "faa")) |>
  mutate(Город = unname(city_ru[as.character(dest)])) |>
  relocate(Аэропорт, Город, .after = dest)
print(top_dest, n = 10)
write.csv(top_dest, "results/tab_top_dest.csv", row.names = FALSE, fileEncoding = "UTF-8")

# 4.6. Ранжирование направлений внутри каждого аэропорта
cat("\n4.6. Три самых популярных направления в каждом аэропорту\n")
rank_dest <- flights_clean |>
  count(origin, dest) |>
  group_by(origin) |>
  mutate(Место = rank(desc(n), ties.method = "first")) |>
  filter(Место <= 3) |>
  arrange(origin, Место)
print(rank_dest, n = 12)
write.csv(rank_dest, "results/tab_rank_dest.csv", row.names = FALSE, fileEncoding = "UTF-8")

# 4.7. Будни и выходные
cat("\n4.7. Сравнение будних и выходных дней\n")
weekend_stats <- flights_clean |>
  group_by(Выходной = if_else(is_weekend, "Выходные", "Будни")) |>
  summarise(
    Рейсов           = n(),
    Средняя_задержка = round(mean(dep_delay), 1),
    Медиана          = median(dep_delay),
    Доля_вовремя     = round(100 * mean(arr_delay <= 15), 1),
    .groups = "drop"
  )
print(weekend_stats)
write.csv(weekend_stats, "results/tab_weekend.csv", row.names = FALSE, fileEncoding = "UTF-8")

# ----------------------------------------------------------------------------
# 5. ОПИСАТЕЛЬНЫЕ СТАТИСТИКИ И ВИЗУАЛИЗАЦИИ
# ----------------------------------------------------------------------------
cat("\n\n===== 5. ОПИСАТЕЛЬНЫЕ СТАТИСТИКИ =====\n")

describe_var <- function(x) {
  q <- quantile(x, c(0, 0.25, 0.5, 0.75, 1), names = FALSE)
  data.frame(
    Среднее = mean(x), Медиана = median(x), Ст_откл = sd(x),
    Мин = q[1], Q1 = q[2], Q3 = q[4], Макс = q[5]
  )
}

vars <- c("dep_delay", "arr_delay", "distance", "air_time", "speed_mph")
stats_tbl <- do.call(rbind, lapply(vars, function(v) describe_var(flights_clean[[v]])))
stats_tbl <- data.frame(Показатель = vars, stats_tbl, row.names = NULL)
stats_tbl[, -1] <- round(stats_tbl[, -1], 2)
cat("\nОсновные описательные статистики:\n")
print(stats_tbl)
write.csv(stats_tbl, "results/tab_stats.csv", row.names = FALSE, fileEncoding = "UTF-8")

cat("\nКвантили задержки прибытия, мин:\n")
q_arr <- quantile(flights_clean$arr_delay,
                  c(0, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 1))
print(q_arr)
q_tbl <- data.frame(
  Квантиль = c("0 %", "1 %", "5 %", "25 %", "50 %", "75 %", "95 %", "99 %", "100 %"),
  Значение = as.numeric(q_arr)
)
write.csv(q_tbl, "results/tab_quantiles.csv", row.names = FALSE, fileEncoding = "UTF-8")

# Выбросы по правилу 1,5 IQR
q1 <- quantile(flights_clean$arr_delay, 0.25)
q3 <- quantile(flights_clean$arr_delay, 0.75)
iqr <- q3 - q1
lower <- q1 - 1.5 * iqr
upper <- q3 + 1.5 * iqr
n_out <- sum(flights_clean$arr_delay < lower | flights_clean$arr_delay > upper)
cat("\nПравило 1,5 IQR для задержки прибытия:\n")
cat("  Q1 = ", q1, ", Q3 = ", q3, ", IQR = ", iqr, "\n", sep = "")
cat("  Границы: [", lower, "; ", upper, "]\n", sep = "")
cat("  Выбросов: ", n_out, " (", round(100 * n_out / nrow(flights_clean), 2), " %)\n", sep = "")

# Асимметрия и эксцесс
skewness <- function(x) {
  n <- length(x); m <- mean(x); s <- sd(x)
  n / ((n - 1) * (n - 2)) * sum(((x - m) / s)^3)
}
kurtosis <- function(x) {
  n <- length(x); m <- mean(x); s <- sd(x)
  n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * sum(((x - m) / s)^4) -
    3 * (n - 1)^2 / ((n - 2) * (n - 3))
}
cat("\nФорма распределения задержки прибытия:\n")
cat("  асимметрия: ", round(skewness(flights_clean$arr_delay), 2), "\n", sep = "")
cat("  эксцесс:    ", round(kurtosis(flights_clean$arr_delay), 2), "\n", sep = "")

cat("\nКоэффициенты корреляции:\n")
cat("  distance ~ air_time:  ", round(cor(flights_clean$distance, flights_clean$air_time), 3), "\n", sep = "")
cat("  dep_delay ~ arr_delay:", round(cor(flights_clean$dep_delay, flights_clean$arr_delay), 3), "\n", sep = "")

# --- Визуализация 1: гистограмма задержек прибытия ---
p1 <- flights_clean |>
  filter(arr_delay >= -60, arr_delay <= 180) |>
  ggplot(aes(x = arr_delay)) +
  geom_histogram(binwidth = 5, fill = "#2c7fb8", colour = "white", linewidth = 0.2) +
  geom_vline(xintercept = mean(flights_clean$arr_delay),
             colour = "#d7301f", linetype = "dashed", linewidth = 0.9) +
  geom_vline(xintercept = median(flights_clean$arr_delay),
             colour = "#238b45", linetype = "dotted", linewidth = 0.9) +
  labs(
    title = "Распределение задержек прибытия рейсов (2013 г.)",
    subtitle = "Показаны задержки от -60 до 180 минут",
    x = "Задержка прибытия, мин", y = "Число рейсов",
    caption = "Красный пунктир — среднее, зелёная точечная линия — медиана"
  ) +
  theme_minimal(base_size = 13)
ggsave("results/plot1_hist_arr_delay.png", p1, width = 9, height = 5.5, dpi = 150)

# --- Визуализация 2: коробчатые диаграммы по авиакомпаниям ---
p2 <- flights_clean |>
  ggplot(aes(x = reorder(carrier, dep_delay, FUN = mean),
             y = dep_delay, fill = carrier)) +
  geom_boxplot(outlier.shape = NA, show.legend = FALSE) +
  coord_cartesian(ylim = c(-30, 120)) +
  labs(
    title = "Задержки вылета по авиакомпаниям",
    subtitle = "Авиакомпании упорядочены по средней задержке; выбросы не показаны",
    x = "Код авиакомпании", y = "Задержка вылета, мин"
  ) +
  theme_minimal(base_size = 13)
ggsave("results/plot2_box_carrier.png", p2, width = 9, height = 5.5, dpi = 150)

# --- Визуализация 3: динамика средней задержки по месяцам ---
by_month <- flights_clean |>
  group_by(month_name, origin) |>
  summarise(Средняя_задержка = mean(arr_delay), .groups = "drop")

p3 <- ggplot(by_month, aes(x = month_name, y = Средняя_задержка,
                           colour = origin, group = origin)) +
  geom_line(linewidth = 1) +
  geom_point(size = 2.5) +
  labs(
    title = "Средняя задержка прибытия по месяцам и аэропортам",
    x = "Месяц", y = "Средняя задержка, мин", colour = "Аэропорт"
  ) +
  theme_minimal(base_size = 13) +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave("results/plot3_month_origin.png", p3, width = 9, height = 5.5, dpi = 150)

# --- Визуализация 4: зависимость времени полёта от расстояния ---
set.seed(123)
samp <- flights_clean |> sample_n(5000)

p4 <- ggplot(samp, aes(x = distance, y = air_time, colour = origin)) +
  geom_point(alpha = 0.35, size = 1) +
  geom_smooth(method = "lm", se = FALSE, linewidth = 1) +
  labs(
    title = "Зависимость времени полёта от расстояния",
    subtitle = "Случайная выборка 5000 рейсов",
    x = "Расстояние, мили", y = "Время в воздухе, мин", colour = "Аэропорт"
  ) +
  theme_minimal(base_size = 13)
ggsave("results/plot4_distance_airtime.png", p4, width = 9, height = 5.5, dpi = 150)

cat("\nГрафики сохранены в папку results/\n")

sink()

cat("Готово. Результаты в папке results/\n")
