"""Эксперимент из шага 6: прогоняет четыре заранее подготовленных вопроса через ask.py.

Для каждого вопроса выполняется то же, что в python ask.py: поиск трёх фрагментов
и два ответа модели («С RAG» и «Без RAG»). Результаты сохраняются в output/:
  experiment.json — всё целиком (полные тексты фрагментов и запросов);
  experiment.md   — таблицы и ответы в виде, удобном для вставки в report.md.

Запуск из папки проекта:  python experiment.py
"""
import json
import os
import sys

from openai import APIConnectionError, APIStatusError

from ask import INDEX_FILE, OUTPUT_DIR, answer_question, connect, load_index

# Вопросы и ожидаемые результаты записаны в report.md до запуска.
QUESTIONS = [
    ("1. Прямой вопрос по корпусу",
     "Что делает команда git reset --soft HEAD~ с веткой, индексом и рабочим каталогом?"),
    ("2. Тот же вопрос другими словами",
     "Как убрать последний коммит из истории ветки, но оставить все сделанные изменения "
     "подготовленными к новому коммиту?"),
    ("3. Есть похожий, но неподходящий фрагмент",
     "Я случайно добавил файл в индекс командой git add. Как убрать его из индекса, "
     "но не потерять изменения в самом файле?"),
    ("4. Близкая тема, ответа в корпусе нет",
     "Как отменить коммит, который уже отправлен в общий репозиторий, не переписывая историю, "
     "чтобы коллегам не пришлось заново сливать свою работу?"),
]


def excerpt(text: str, length: int = 160) -> str:
    """Короткая выдержка: текст без строки-заголовка, в одну строку."""
    body = text.split("\n", 1)[-1].replace("\n", " ").replace("|", "\\|")
    return body[:length] + ("…" if len(body) > length else "")


def answer_block(title: str, info: dict) -> list[str]:
    lines = [f"**{title}**"]
    if "total_tokens" in info:
        lines.append(f"(статус {info['status']}; токены: запрос {info['input_tokens']}, "
                     f"ответ {info['output_tokens']}, всего {info['total_tokens']})")
    lines += [""] + [f"> {line}" if line else ">" for line in info["text"].split("\n")] + [""]
    for warning in info["warnings"]:
        lines.append(f"ВНИМАНИЕ: {warning}\n")
    return lines


def to_markdown(kind: str, result: dict) -> str:
    lines = [f"### {kind}", "", f"**Вопрос:** {result['question']}", "",
             "| Место | id | Сходство | Источник | Выдержка |", "|---|---|---|---|---|"]
    for place, item in enumerate(result["top"], start=1):
        source = item["source"].split(";")[0]
        lines.append(f"| {place} | {item['id']} | {item['score']:.3f} | {source} | "
                     f"{excerpt(item['text'])} |")
    lines.append("")
    lines += answer_block("Ответ с RAG", result["with_rag"])
    lines += answer_block("Ответ без RAG", result["without_rag"])
    return "\n".join(lines)


def main() -> None:
    settings = connect()
    records, vectors = load_index(INDEX_FILE)
    results = []
    for kind, question in QUESTIONS:
        print(f"\n\n########## {kind} ##########\nВопрос: {question}")
        try:
            result = answer_question(settings, records, vectors, question)
        except APIConnectionError as error:
            sys.exit(f"[подключение] Нет связи с {error.request.url} (есть ли интернет?): {error}")
        except APIStatusError as error:
            sys.exit(f"[запрос к {error.request.url}] Сервер вернул ошибку "
                     f"{error.status_code}: {error.message}")
        result["kind"] = kind
        results.append(result)

    header = (f"Модели эмбеддингов: документы — {os.environ['EMB_DOC_MODEL']}, "
              f"вопросы — {settings['embedding_model']}\n\n"
              f"Языковая модель: {settings['llm_model']}\n\n")
    try:
        OUTPUT_DIR.mkdir(exist_ok=True)
        with open(OUTPUT_DIR / "experiment.json", "w", encoding="utf-8") as file:
            json.dump(results, file, ensure_ascii=False, indent=2)
        with open(OUTPUT_DIR / "experiment.md", "w", encoding="utf-8") as file:
            file.write(header + "\n\n".join(to_markdown(r["kind"], r) for r in results) + "\n")
    except OSError as error:
        sys.exit(f"[запись в {OUTPUT_DIR}] {error}")
    print(f"\nГотово: {OUTPUT_DIR / 'experiment.md'} и {OUTPUT_DIR / 'experiment.json'}")


if __name__ == "__main__":
    main()
