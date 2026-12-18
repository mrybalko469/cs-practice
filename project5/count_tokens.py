"""Проверка длины фрагментов токенизатором модели (ТЗ, этап 1, п. 6).

Норма — 150–300 токенов на фрагмент, предел — 2000. Бюджет запроса к генератору
вместе с ответом — 4000 токенов: в него должны поместиться инструкция, вопрос,
три фрагмента с id и ответ длиной до MAX_OUTPUT_TOKENS.

Запуск из папки проекта:
  python count_tokens.py                    — токенизаторы Qwen скачиваются с Hugging Face
  python count_tokens.py путь/tokenizer.json — если tokenizer.json выдал преподаватель
"""
import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

from ask import INSTRUCTIONS, MAX_OUTPUT_TOKENS, TOKEN_BUDGET, TOP_K, build_rag_input

CORPUS_FILE = "corpus.json"
RESULT_FILE = Path("output") / "tokens.txt"
FRAGMENT_LIMIT = 2000
SAMPLE_QUESTION = ("Как убрать последний коммит из истории ветки, но оставить все сделанные "
                   "изменения подготовленными к новому коммиту?")


def count(tokenizer: Tokenizer, text: str) -> int:
    return len(tokenizer.encode(text, add_special_tokens=False).ids)


def check(name: str, tokenizer: Tokenizer, corpus: list[dict]) -> list[str]:
    """Возвращает строки отчёта о длине фрагментов для одного токенизатора."""
    sizes = sorted((count(tokenizer, record["text"]), record["id"]) for record in corpus)
    numbers = [size for size, _ in sizes]
    too_long = [fragment_id for size, fragment_id in sizes if size > FRAGMENT_LIMIT]
    lines = [
        f"=== Токенизатор: {name} ===",
        f"Фрагментов: {len(sizes)}; минимум {numbers[0]}, медиана {numbers[len(numbers) // 2]}, "
        f"максимум {numbers[-1]} токенов",
        f"В норме 150–300: {sum(150 <= n <= 300 for n in numbers)}, "
        f"короче 150: {sum(n < 150 for n in numbers)}, длиннее 300: {sum(n > 300 for n in numbers)}",
        f"Длиннее предела {FRAGMENT_LIMIT}: {too_long if too_long else 'нет'}",
        "Самые длинные: " + ", ".join(f"{fid} ({size})" for size, fid in sizes[-TOP_K:]),
    ]

    # Худший случай для генератора: в тройку попали три самых длинных фрагмента.
    by_id = {record["id"]: record for record in corpus}
    longest = [by_id[fragment_id] for _, fragment_id in sizes[-TOP_K:]]
    prompt_tokens = count(tokenizer, INSTRUCTIONS) + count(tokenizer, build_rag_input(SAMPLE_QUESTION, longest))
    total = prompt_tokens + MAX_OUTPUT_TOKENS
    verdict = "укладывается" if total <= TOKEN_BUDGET else "НЕ укладывается"
    lines.append(f"Худший запрос «С RAG»: инструкция + 3 самых длинных фрагмента + вопрос = {prompt_tokens}; "
                 f"+ ответ до {MAX_OUTPUT_TOKENS} = {total} — {verdict} в {TOKEN_BUDGET}")
    return lines


def main() -> None:
    with open(CORPUS_FILE, encoding="utf-8") as file:
        corpus = json.load(file)

    if len(sys.argv) > 1:
        tokenizers = {sys.argv[1]: Tokenizer.from_file(sys.argv[1])}
    else:
        tokenizers = {}
        # Токенизаторы моделей Яндекса не публикуются в виде tokenizer.json, поэтому длину
        # оцениваем токенизаторами Qwen (модели сервера ЮФУ). Фактический расход токенов
        # показывает response.usage в ask.py.
        for name in ("Qwen/Qwen3-Embedding-0.6B", "cyankiwi/Qwen3.8-27B-AWQ-INT4"):
            try:
                tokenizers[name] = Tokenizer.from_pretrained(name)
            except Exception as error:  # нет сети до Hugging Face или нет tokenizer.json в репозитории
                print(f"Не удалось загрузить токенизатор {name}: {error}")
    lines = []
    for name, tokenizer in tokenizers.items():
        lines += check(name, tokenizer, corpus) + [""]
    print("\n".join(lines))
    if lines:
        RESULT_FILE.parent.mkdir(exist_ok=True)
        RESULT_FILE.write_text("\n".join(lines), encoding="utf-8")
        print(f"Сохранено в {RESULT_FILE}")


if __name__ == "__main__":
    main()
