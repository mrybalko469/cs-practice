"""Запускает всю работу по порядку: ответы, NumPy, графики.

Запуск из папки проекта:  python src/main.py
"""

import analysis
import charts
import numpy_block


def main():
    print("=== 1. Анализ на чистом Python -> results/answers.txt ===")
    analysis.main()
    print()
    print("=== 2. NumPy -> results/numpy_output.txt ===")
    numpy_block.main()
    print()
    print("=== 3. Графики Matplotlib -> charts/ ===")
    charts.main()


if __name__ == "__main__":
    main()
