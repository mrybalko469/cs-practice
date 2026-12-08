"""Анализ погоды в Сиэтле и Нью-Йорке (2012–2015).

Исследовательский вопрос:
    Как меняются температура и осадки по месяцам в Сиэтле и Нью-Йорке
    и какой из двух городов на самом деле дождливее?

Программа печатает результаты и записывает их в results/answers.txt.
Запуск из папки проекта:  python src/analysis.py
"""

from load_data import load_rows

CITY_NAMES = {"Seattle": "Сиэтл", "New York": "Нью-Йорк"}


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


def build_answers(rows):
    """Собирает все ответы в один список строк."""
    lines = []
    for section in [section_rows, section_totals]:
        lines.extend(section(rows))
        lines.append("")
    return lines


def main():
    rows = load_rows()
    lines = build_answers(rows)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
