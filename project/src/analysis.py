"""Анализ погоды в Сиэтле и Нью-Йорке (2012–2015).

Исследовательский вопрос:
    Как меняются температура и осадки по месяцам в Сиэтле и Нью-Йорке
    и какой из двух городов на самом деле дождливее?

Программа печатает результаты и записывает их в results/answers.txt.
Запуск из папки проекта:  python src/analysis.py
"""

from load_data import PROJECT_DIR, load_rows

RESULTS_FILE = PROJECT_DIR / "results" / "answers.txt"
QUESTION = ("Как меняются температура и осадки по месяцам в Сиэтле и Нью-Йорке "
            "и какой из двух городов на самом деле дождливее?")

CITY_NAMES = {"Seattle": "Сиэтл", "New York": "Нью-Йорк"}

MONTH_NAMES = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль",
               "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]

WEATHER_NAMES = {
    "sun": "солнце",
    "rain": "дождь",
    "drizzle": "морось",
    "fog": "туман",
    "snow": "снег",
}


# ---------- Простые функции: сумма, среднее, столбец ----------

def column(rows, name):
    """Значения одного столбца в виде списка."""
    return [row[name] for row in rows]


def total(values):
    """Сумма списка чисел."""
    result = 0
    for value in values:
        result += value
    return result


def mean(values):
    """Среднее значение списка чисел (для пустого списка — 0)."""
    if len(values) == 0:
        return 0
    return total(values) / len(values)


def select(rows, key, value):
    """Только те строки, у которых в поле key стоит value."""
    return [row for row in rows if row[key] == value]


# ---------- Группировка по категориям ----------

def count_by(rows, key):
    """Сколько строк в каждой группе: {группа: количество}."""
    counts = {}
    for row in rows:
        group = row[key]
        counts[group] = counts.get(group, 0) + 1
    return counts


def sum_by(rows, key, field):
    """Сумма поля field в каждой группе: {группа: сумма}."""
    sums = {}
    for row in rows:
        group = row[key]
        sums[group] = sums.get(group, 0) + row[field]
    return sums


def mean_by(rows, key, field):
    """Среднее поля field в каждой группе: {группа: среднее}."""
    sums = sum_by(rows, key, field)
    counts = count_by(rows, key)
    return {group: sums[group] / counts[group] for group in sums}


def key_of_max(values_by_group):
    """Группа, у которой значение в словаре самое большое."""
    best = None
    for group in values_by_group:
        if best is None or values_by_group[group] > values_by_group[best]:
            best = group
    return best


def years_count(rows):
    """Сколько разных лет есть в данных."""
    return len(set(column(rows, "year")))


def monthly_temperature(rows):
    """Средняя температура дня по месяцам: {номер месяца: °C}."""
    return mean_by(rows, "month", "temp_mean")


def monthly_precipitation(rows):
    """Осадки по месяцам в среднем за один год: {номер месяца: мм}.

    Складываем осадки каждого месяца за все годы и делим на число лет.
    """
    sums = sum_by(rows, "month", "precipitation")
    years = years_count(rows)
    return {month: sums[month] / years for month in sums}


# ---------- Новые числа, которых нет в CSV ----------

def add_computed_columns(rows):
    """Добавляет в каждую строку три новых поля, которых нет в CSV:

    temp_mean = (temp_max + temp_min) / 2  — средняя температура дня, °C;
    amplitude = temp_max - temp_min        — суточный перепад температуры, °C;
    wet_day   = 1, если precipitation > 0  — был ли в этот день хоть какой-то осадок.
    """
    for row in rows:
        row["temp_mean"] = (row["temp_max"] + row["temp_min"]) / 2
        row["amplitude"] = row["temp_max"] - row["temp_min"]
        row["wet_day"] = 1 if row["precipitation"] > 0 else 0
    return rows


def fmt(number, digits=1):
    """Число в русском формате: 8604.6 -> '8 604,6'."""
    text = f"{number:,.{digits}f}"
    return text.replace(",", " ").replace(".", ",")


# ---------- Сборка ответов ----------

def section_rows(rows):
    """Пункт 1: сколько строк прочитано и за какой период."""
    lines = ["1. Сколько данных"]
    lines.append(f"   Строк прочитано из файла: {len(rows)}")
    for city, name in CITY_NAMES.items():
        lines.append(f"   из них {name}: {len(select(rows, 'city', city))}")
    dates = column(rows, "date")
    lines.append(f"   Период: {min(dates)} — {max(dates)}")
    return lines


def section_totals(rows):
    """Пункт 2: сумма и среднее выбранных числовых столбцов."""
    lines = ["2. Сумма и среднее"]
    precipitation = column(rows, "precipitation")
    temp_max = column(rows, "temp_max")
    lines.append(f"   Сумма осадков за весь период (оба города): {fmt(total(precipitation))} мм")
    lines.append(f"   Средние осадки за день: {fmt(mean(precipitation), 2)} мм")
    lines.append(f"   Средняя максимальная температура дня: {fmt(mean(temp_max))} °C")
    return lines


def section_categories(rows):
    """Пункт 3: категория с самым большим значением."""
    lines = ["3. Категория с самым большим значением"]

    days = count_by(rows, "weather")
    top = key_of_max(days)
    lines.append(f"   Самый частый тип погоды: {WEATHER_NAMES[top]} — "
                 f"{days[top]} дней из {len(rows)}")

    rain_by_type = mean_by(rows, "weather", "precipitation")
    top = key_of_max(rain_by_type)
    lines.append(f"   Тип погоды с самыми большими осадками за день: {WEATHER_NAMES[top]} — "
                 f"{fmt(rain_by_type[top])} мм в среднем")

    rain_by_city = sum_by(rows, "city", "precipitation")
    top = key_of_max(rain_by_city)
    lines.append(f"   Город с наибольшей суммой осадков: {CITY_NAMES[top]} — "
                 f"{fmt(rain_by_city[top])} мм за {years_count(rows)} года")

    lines.append("   Дней по типам погоды (оба города):")
    for weather in sorted(days, key=days.get, reverse=True):
        share = days[weather] / len(rows) * 100
        lines.append(f"     {WEATHER_NAMES[weather]:<8} {days[weather]:>5} дн. ({fmt(share)}%)")
    return lines


def section_months(rows):
    """Пункт 4: значения по месяцам и по годам."""
    lines = ["4. По месяцам и по годам"]
    lines.append("   Средняя температура дня (°C) и осадки за месяц (мм, в среднем за год):")
    lines.append(f"   {'месяц':<10} {'Сиэтл, °C':>10} {'Нью-Йорк, °C':>13}"
                 f" {'Сиэтл, мм':>10} {'Нью-Йорк, мм':>13}")

    seattle = select(rows, "city", "Seattle")
    new_york = select(rows, "city", "New York")
    temp_s, temp_n = monthly_temperature(seattle), monthly_temperature(new_york)
    rain_s, rain_n = monthly_precipitation(seattle), monthly_precipitation(new_york)
    for month in range(1, 13):
        lines.append(f"   {MONTH_NAMES[month - 1]:<10} {fmt(temp_s[month]):>10} {fmt(temp_n[month]):>13}"
                     f" {fmt(rain_s[month]):>10} {fmt(rain_n[month]):>13}")

    for city, temps, rains in [("Seattle", temp_s, rain_s), ("New York", temp_n, rain_n)]:
        warm, wet = key_of_max(temps), key_of_max(rains)
        lines.append(f"   {CITY_NAMES[city]}: самый тёплый месяц — {MONTH_NAMES[warm - 1]} "
                     f"({fmt(temps[warm])} °C), самый дождливый — {MONTH_NAMES[wet - 1]} "
                     f"({fmt(rains[wet])} мм)")

    lines.append("   Сумма осадков по годам, мм:")
    for year in sorted(set(column(rows, "year"))):
        year_rows = select(rows, "year", year)
        rain = sum_by(year_rows, "city", "precipitation")
        lines.append(f"     {year}: Сиэтл {fmt(rain['Seattle'])}, Нью-Йорк {fmt(rain['New York'])}")
    return lines


def city_summary(rows):
    """Главные числа по одному городу в виде словаря."""
    years = years_count(rows)
    wet_days = total(column(rows, "wet_day"))
    rain = total(column(rows, "precipitation"))
    temps = monthly_temperature(rows)
    return {
        "temp_mean": mean(column(rows, "temp_mean")),
        "rain_per_year": rain / years,
        "wet_days_per_year": wet_days / years,
        "rain_per_wet_day": rain / wet_days,
        "season_range": max(temps.values()) - min(temps.values()),
        "hottest_day": max(column(rows, "temp_max")),
        "coldest_night": min(column(rows, "temp_min")),
    }


def section_compare(rows):
    """Пункт 5: сравнение двух групп — Сиэтла и Нью-Йорка."""
    lines = ["5. Сравнение двух городов: Сиэтл и Нью-Йорк"]
    summary = {city: city_summary(select(rows, "city", city)) for city in CITY_NAMES}
    s, n = summary["Seattle"], summary["New York"]

    table = [
        ("Средняя температура дня, °C", "temp_mean", 1),
        ("Осадков за год в среднем, мм", "rain_per_year", 1),
        ("Дней с осадками за год", "wet_days_per_year", 0),
        ("Осадков на один мокрый день, мм", "rain_per_wet_day", 1),
        ("Разница самого тёплого и холодного месяца, °C", "season_range", 1),
        ("Самый жаркий день (temp_max), °C", "hottest_day", 1),
        ("Самая холодная ночь (temp_min), °C", "coldest_night", 1),
    ]
    lines.append(f"   {'показатель':<47} {'Сиэтл':>8} {'Нью-Йорк':>9}")
    for title, key, digits in table:
        lines.append(f"   {title:<47} {fmt(s[key], digits):>8} {fmt(n[key], digits):>9}")

    # Короткий вывод: у какого города какой показатель больше.
    def leader(key):
        return CITY_NAMES[key_of_max({city: summary[city][key] for city in summary})]

    lines.append(f"   Больше дней с осадками: {leader('wet_days_per_year')}")
    lines.append(f"   Больше осадков за год: {leader('rain_per_year')}")
    lines.append(f"   Сильнее осадки за один мокрый день: {leader('rain_per_wet_day')}")
    lines.append(f"   Сильнее разница зимы и лета: {leader('season_range')}")
    return lines


def section_computed(rows):
    """Пункт 6: числа, которые программа считает сама по формулам."""
    lines = ["6. Новые показатели (их нет в CSV, программа считает сама)"]
    lines.append("   Средняя температура дня = (temp_max + temp_min) / 2")
    lines.append("   Суточный перепад        = temp_max - temp_min")
    lines.append(f"   Средняя температура дня, оба города: {fmt(mean(column(rows, 'temp_mean')))} °C")
    lines.append(f"   Средний суточный перепад, оба города: {fmt(mean(column(rows, 'amplitude')))} °C")

    amplitude_by_city = mean_by(rows, "city", "amplitude")
    for city, name in CITY_NAMES.items():
        lines.append(f"   Средний перепад, {name}: {fmt(amplitude_by_city[city])} °C")

    lines.append("   Перепад в сухие и в мокрые дни (мокрый день = осадки > 0):")
    for city, name in CITY_NAMES.items():
        city_rows = select(rows, "city", city)
        dry = mean(column(select(city_rows, "wet_day", 0), "amplitude"))
        wet = mean(column(select(city_rows, "wet_day", 1), "amplitude"))
        lines.append(f"     {name}: сухой день {fmt(dry)} °C, мокрый день {fmt(wet)} °C")
    return lines


def build_answers(rows):
    """Собирает все ответы в один список строк."""
    lines = [
        "Погода в Сиэтле и Нью-Йорке, 2012–2015",
        f"Вопрос: {QUESTION}",
        "Файл: data/source.csv. Все числа ниже посчитаны программой src/analysis.py.",
        "",
    ]
    sections = [section_rows, section_totals, section_categories,
                section_months, section_compare, section_computed]
    for section in sections:
        lines.extend(section(rows))
        lines.append("")
    return lines


def save_answers(lines, path=RESULTS_FILE):
    """Записывает строки ответа в текстовый файл."""
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))


def main():
    rows = add_computed_columns(load_rows())
    lines = build_answers(rows)
    print("\n".join(lines))
    save_answers(lines)
    print(f"Ответы записаны в {RESULTS_FILE.relative_to(PROJECT_DIR)}")


if __name__ == "__main__":
    main()
