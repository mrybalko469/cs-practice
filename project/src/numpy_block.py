"""NumPy: те же данные из data/source.csv, но в виде массивов.

Запуск из папки проекта:  python src/numpy_block.py
Вывод печатается и сохраняется в results/numpy_output.txt.
"""

import numpy as np

from load_data import PROJECT_DIR, load_rows

OUTPUT_FILE = PROJECT_DIR / "results" / "numpy_output.txt"


def main():
    rows = load_rows()
    lines = []

    def show(title, value):
        """Печатает строку и запоминает её для файла."""
        text = f"{title}: {value}"
        print(text)
        lines.append(text)

    # 1. Одномерный массив: максимальная температура каждого дня (°C).
    values = np.array([row["temp_max"] for row in rows])
    show("Форма массива temp_max", values.shape)         # (2922,) — 2922 числа
    show("Среднее temp_max, °C", round(values.mean(), 2))
    show("Максимум temp_max, °C", values.max())

    # 2. Маска: values > values.mean() даёт массив True/False той же длины.
    #    values[маска] оставляет только те дни, где стоит True.
    above_average = values[values > values.mean()]
    show("Дней теплее среднего", len(above_average))

    # 3. Таблица из двух числовых столбцов: temp_max и temp_min.
    #    Каждая строка таблицы — один день: [максимум, минимум].
    table = np.array([[row["temp_max"], row["temp_min"]] for row in rows])
    show("Форма таблицы", table.shape)                   # (2922, 2): строки, столбцы
    show("Срез table[:3, :2] — первые три строки, два столбца", "\n" + str(table[:3, :2]))

    # 4. Новый столбец без цикла: из первого столбца вычитаем второй.
    amplitude = table[:, 0] - table[:, 1]
    show("Средний суточный перепад, °C", round(amplitude.mean(), 2))

    # 5. Маска по городу: сравнение двух групп.
    cities = np.array([row["city"] for row in rows])
    show("Средний temp_max в Сиэтле, °C", round(values[cities == "Seattle"].mean(), 2))
    show("Средний temp_max в Нью-Йорке, °C", round(values[cities == "New York"].mean(), 2))

    # 6. Маска по осадкам: перепад в сухие и в мокрые дни.
    rain = np.array([row["precipitation"] for row in rows])
    show("Перепад в сухие дни, °C", round(amplitude[rain == 0].mean(), 2))
    show("Перепад в мокрые дни, °C", round(amplitude[rain > 0].mean(), 2))
    show("Дней с жарой выше 30 °C", int((values > 30).sum()))

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print(f"Вывод NumPy записан в {OUTPUT_FILE.relative_to(PROJECT_DIR)}")


if __name__ == "__main__":
    main()
