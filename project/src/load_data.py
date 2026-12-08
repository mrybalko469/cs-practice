"""Чтение CSV-файла с погодой.

Файл data/source.csv: ежедневная погода в Сиэтле и Нью-Йорке за 2012–2015 годы.
Столбцы: location, date, precipitation, temp_max, temp_min, wind, weather.
"""

import csv
from pathlib import Path

# Папка проекта: на уровень выше папки src.
# Так программа находит файлы, из какой бы папки её ни запустили.
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "source.csv"

# Столбцы, которые нужно превратить из текста в числа.
NUMBER_COLUMNS = ["precipitation", "temp_max", "temp_min", "wind"]


def convert_row(raw):
    """Превращает строку CSV (в ней всё — текст) в словарь с нужными типами.

    Год и месяц берём прямо из даты вида "2012-01-31":
    символы [0:4] — год, символы [5:7] — месяц.
    """
    row = {
        "city": raw["location"],
        "date": raw["date"],
        "year": int(raw["date"][0:4]),
        "month": int(raw["date"][5:7]),
        "weather": raw["weather"],
    }
    for column in NUMBER_COLUMNS:
        row[column] = float(raw[column])
    return row


def load_rows(path=DATA_FILE):
    """Читает CSV-файл и возвращает список словарей, по одному на строку."""
    rows = []
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for raw in reader:
            rows.append(convert_row(raw))
    return rows


if __name__ == "__main__":
    rows = load_rows()
    print("Прочитано строк:", len(rows))
    print("Первая строка:", rows[0])
    print("Последняя строка:", rows[-1])
