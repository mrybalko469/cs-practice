"""Графики Matplotlib по data/source.csv. Все картинки сохраняются в папку charts/.

Запуск из папки проекта:  python src/charts.py
"""

import matplotlib

matplotlib.use("Agg")  # рисуем в файл, окно не нужно
import matplotlib.pyplot as plt

from analysis import (CITY_NAMES, WEATHER_NAMES, add_computed_columns, column, count_by,
                      fmt, mean, monthly_precipitation, monthly_temperature, select)
from load_data import PROJECT_DIR, load_rows

CHARTS_DIR = PROJECT_DIR / "charts"

# Один цвет на город во всех графиках.
CITY_COLORS = {"Seattle": "#257de0", "New York": "#f47230"}
MONTH_SHORT = ["янв", "фев", "мар", "апр", "май", "июн",
               "июл", "авг", "сен", "окт", "ноя", "дек"]

# Общий спокойный стиль: тонкая сетка, без верхней и правой рамки.
plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.edgecolor": "#bdbdbd",
    "axes.labelcolor": "#444444",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,  # сетка под столбцами, а не поверх
    "grid.color": "#e6e6e6",
    "grid.linewidth": 0.8,
    "xtick.color": "#555555",
    "ytick.color": "#555555",
    "text.color": "#191919",
    "legend.frameon": False,
})


def save(fig, name):
    """Сохраняет график в charts/ и закрывает его."""
    path = CHARTS_DIR / name
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("Сохранён график:", path.relative_to(PROJECT_DIR))


def line_temperature_by_month(rows):
    """1. Линия: средняя температура дня по месяцам в двух городах."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    months = list(range(1, 13))
    for city, name in CITY_NAMES.items():
        temps = monthly_temperature(select(rows, "city", city))
        ax.plot(months, [temps[m] for m in months], color=CITY_COLORS[city],
                linewidth=2, marker="o", markersize=5, label=name)
    ax.set_title("Средняя температура дня по месяцам, 2012–2015")
    ax.set_xlabel("Месяц")
    ax.set_ylabel("Температура, °C")
    ax.set_xticks(months, MONTH_SHORT)
    ax.axhline(0, color="#9e9e9e", linewidth=0.8)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    save(fig, "1_line_temperature_by_month.png")


def bar_days_by_weather(rows):
    """2. Столбцы: сколько дней каждого типа погоды было в каждом городе."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    all_days = count_by(rows, "weather")
    weather_types = sorted(all_days, key=all_days.get, reverse=True)
    width = 0.38
    for i, (city, name) in enumerate(CITY_NAMES.items()):
        days = count_by(select(rows, "city", city), "weather")
        x = [n + (i - 0.5) * width for n in range(len(weather_types))]
        ax.bar(x, [days.get(w, 0) for w in weather_types], width=width,
               color=CITY_COLORS[city], edgecolor="white", linewidth=1.5, label=name)
    ax.set_title("Сколько дней каждого типа погоды, 2012–2015")
    ax.set_xlabel("Тип погоды")
    ax.set_ylabel("Число дней")
    ax.set_xticks(range(len(weather_types)), [WEATHER_NAMES[w] for w in weather_types])
    ax.set_ylim(bottom=0)  # ось с числами начинается с нуля
    ax.grid(axis="x", visible=False)
    ax.legend()
    save(fig, "2_bar_days_by_weather.png")


def hist_daily_temperature(rows):
    """3. Гистограмма: распределение средней температуры дня.

    Две панели (по одной на город) с одинаковыми интервалами,
    чтобы распределения было удобно сравнивать.
    """
    fig, axes = plt.subplots(2, 1, figsize=(8, 5.5), sharex=True, sharey=True)
    bins = list(range(-14, 34, 2))  # интервалы по 2 °C
    for ax, (city, name) in zip(axes, CITY_NAMES.items()):
        temps = column(select(rows, "city", city), "temp_mean")
        ax.hist(temps, bins=bins, color=CITY_COLORS[city], edgecolor="white", linewidth=1)
        average = mean(temps)
        ax.axvline(average, color="#191919", linewidth=1.2)
        ax.text(average + 0.4, ax.get_ylim()[1] * 0.92, f"среднее {fmt(average)} °C",
                fontsize=9, va="top")
        ax.set_title(name, fontsize=11, fontweight="normal", loc="left")
        ax.set_ylabel("Число дней")
        ax.grid(axis="x", visible=False)
    axes[1].set_xlabel("Средняя температура дня, °C")
    fig.suptitle("Распределение средней температуры дня, 2012–2015",
                 x=0.125, ha="left", fontsize=13, fontweight="bold")
    save(fig, "3_hist_daily_temperature.png")


def scatter_rain_vs_amplitude(rows):
    """4. Точки: осадки за день и суточный перепад температуры."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for city, name in CITY_NAMES.items():
        city_rows = select(rows, "city", city)
        ax.scatter(column(city_rows, "precipitation"), column(city_rows, "amplitude"),
                   s=14, alpha=0.45, color=CITY_COLORS[city], edgecolors="none", label=name)
    ax.set_title("В дни с осадками суточный перепад температуры меньше")
    ax.set_xlabel("Осадки за день, мм")
    ax.set_ylabel("Перепад temp_max − temp_min, °C")
    ax.set_xlim(left=-2)
    ax.set_ylim(bottom=0)
    ax.legend(markerscale=2, loc="upper right")
    # Подпись со средними: сухие дни (осадки = 0) и дни с осадками.
    dry = mean(column(select(rows, "wet_day", 0), "amplitude"))
    wet = mean(column(select(rows, "wet_day", 1), "amplitude"))
    ax.text(0.98, 0.78, f"Средний перепад:\nсухие дни — {fmt(dry)} °C\n"
            f"дни с осадками — {fmt(wet)} °C", transform=ax.transAxes,
            ha="right", va="top", fontsize=9, color="#444444")
    save(fig, "4_scatter_rain_vs_amplitude.png")


def line_precipitation_by_month(rows):
    """5. Дополнительно — линия: осадки по месяцам (в среднем за год)."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    months = list(range(1, 13))
    for city, name in CITY_NAMES.items():
        rain = monthly_precipitation(select(rows, "city", city))
        ax.plot(months, [rain[m] for m in months], color=CITY_COLORS[city],
                linewidth=2, marker="o", markersize=5, label=name)
        # Подпись города у правого конца линии вместо легенды.
        ax.text(12.3, rain[12], name, color="#191919", va="center", fontsize=10)
    ax.set_title("Осадки по месяцам, в среднем за 2012–2015")
    ax.set_xlabel("Месяц")
    ax.set_ylabel("Осадки за месяц, мм")
    ax.set_xticks(months, MONTH_SHORT)
    ax.set_xlim(0.5, 13.6)
    ax.set_ylim(bottom=0)
    ax.grid(axis="x", visible=False)
    save(fig, "5_line_precipitation_by_month.png")


def main():
    CHARTS_DIR.mkdir(exist_ok=True)
    rows = add_computed_columns(load_rows())
    line_temperature_by_month(rows)
    bar_days_by_weather(rows)
    hist_daily_temperature(rows)
    scatter_rain_vs_amplitude(rows)
    line_precipitation_by_month(rows)


if __name__ == "__main__":
    main()
