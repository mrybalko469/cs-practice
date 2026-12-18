"""Отвечает на вопросы по корпусу Pro Git с помощью RAG.

1. Загружает готовый index.json (его строит build_index.py).
2. Получает вектор вопроса той же моделью эмбеддингов и находит три фрагмента
   с наибольшим косинусным сходством.
3. Задаёт вопрос языковой модели два раза: с найденными фрагментами («С RAG»)
   и без них («Без RAG»), с одной и той же инструкцией и настройками.
4. Сохраняет вопрос, тройку фрагментов и оба ответа в папку output/.

Запуск из папки проекта:  python ask.py
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI

INDEX_FILE = "index.json"
OUTPUT_DIR = Path("output")
TOP_K = 3                # сколько фрагментов передаём модели
MAX_OUTPUT_TOKENS = 1500  # предел длины ответа модели
TOKEN_BUDGET = 4000       # запрос вместе с ответом должен уложиться в 4000 токенов

# Одна инструкция для обоих запросов: и «С RAG», и «Без RAG».
INSTRUCTIONS = (
    "Ты отвечаешь на вопросы о системе контроля версий Git. Отвечай по-русски, "
    "коротко: не больше пяти предложений.\n"
    "Если в сообщении есть фрагменты с метками вида [F01], отвечай только по ним "
    "и после каждого утверждения ставь метку фрагмента, из которого оно взято, например [F12]. "
    "Если во фрагментах нет сведений для ответа, прямо скажи об этом и перечисли, "
    "каких именно сведений не хватает. Не дополняй ответ тем, чего нет во фрагментах.\n"
    "Если фрагментов нет, ответь по своим знаниям."
)


def connect() -> dict:
    """Читает .env и создаёт два клиента: модели эмбеддингов и языковая модель
    работают на одном сервере, но на разных портах."""
    load_dotenv()
    try:
        return {
            "embedding_client": OpenAI(api_key=os.environ["LLM_API_KEY"],
                                       base_url=os.environ["EMBEDDING_BASE_URL"]),
            "embedding_model": os.environ["EMBEDDING_MODEL"],
            "llm_client": OpenAI(api_key=os.environ["LLM_API_KEY"],
                                 base_url=os.environ["LLM_BASE_URL"]),
            "llm_model": os.environ["LLM_MODEL"],
            "query_prefix": os.getenv("QUERY_PREFIX", ""),
        }
    except KeyError as error:
        sys.exit(f"[настройки] В файле .env нет переменной {error}")


def load_index(path: str) -> tuple[list[dict], list[np.ndarray]]:
    """Читает индекс один раз и переводит векторы в массивы NumPy."""
    try:
        with open(path, encoding="utf-8") as file:
            records = json.load(file)
        vectors = [np.array(record["embedding"]) for record in records]
    except (OSError, json.JSONDecodeError, KeyError) as error:
        sys.exit(f"[чтение {path}] {error}. Сначала запустите python build_index.py")
    return records, vectors


def embed_question(settings: dict, question: str) -> np.ndarray:
    """Вектор вопроса той же моделью, что и фрагменты, но с префиксом запроса."""
    response = settings["embedding_client"].embeddings.create(
        model=settings["embedding_model"],
        input=[settings["query_prefix"] + question],
        encoding_format="float",
    )
    return np.array(response.data[0].embedding)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Косинус угла между векторами: скалярное произведение, делённое на произведение длин."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def search(question_vector: np.ndarray, records: list[dict],
           vectors: list[np.ndarray]) -> list[tuple[float, dict]]:
    """Возвращает TOP_K пар (оценка, запись) с наибольшим сходством.
    Сортируем по полным значениям оценок, округляем только при выводе."""
    results = []
    for record, vector in zip(records, vectors):
        results.append((cosine_similarity(question_vector, vector), record))
    results.sort(key=lambda pair: pair[0], reverse=True)
    return results[:TOP_K]


def build_rag_input(question: str, fragments: list[dict]) -> str:
    """Текст запроса «С RAG»: подписанные фрагменты с явными границами и вопрос."""
    labelled = [f'[{fragment["id"]}] {fragment["text"]}' for fragment in fragments]
    return ("Фрагменты из книги Pro Git:\n\n"
            + "\n\n---\n\n".join(labelled)
            + f"\n\n---\n\nВопрос: {question}")


def ask_model(settings: dict, user_input: str):
    """Один независимый запрос через Responses API.

    previous_response_id не передаём, поэтому история первого запроса
    не попадает во второй. Настройки у обоих запросов одинаковые.
    """
    return settings["llm_client"].responses.create(
        model=settings["llm_model"],
        instructions=INSTRUCTIONS,
        input=user_input,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        temperature=0,
        # Qwen3 по умолчанию сначала «рассуждает» и тратит на это токены ответа;
        # отключаем рассуждения, чтобы запрос с ответом уложился в бюджет.
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )


def describe_response(response) -> dict:
    """Текст ответа, статус и расход токенов в виде словаря для вывода и сохранения."""
    info = {"status": response.status, "text": response.output_text, "warnings": []}
    if response.status != "completed":
        info["warnings"].append(f"ответ не завершён: {response.incomplete_details}")
    if response.usage is not None:
        info["input_tokens"] = response.usage.input_tokens
        info["output_tokens"] = response.usage.output_tokens
        info["total_tokens"] = response.usage.total_tokens
        if response.usage.total_tokens > TOKEN_BUDGET:
            info["warnings"].append(f"запрос с ответом занял больше {TOKEN_BUDGET} токенов")
    return info


def print_answer(title: str, info: dict) -> None:
    print(f"\n===== {title} =====")
    print(info["text"])
    if "total_tokens" in info:
        print(f"(статус: {info['status']}; токены: запрос {info['input_tokens']}, "
              f"ответ {info['output_tokens']}, всего {info['total_tokens']})")
    else:
        print(f"(статус: {info['status']}; сервер не сообщил расход токенов)")
    for warning in info["warnings"]:
        print(f"ВНИМАНИЕ: {warning}")


def answer_question(settings: dict, records: list[dict], vectors: list[np.ndarray],
                    question: str) -> dict:
    """Полный цикл для одного вопроса: поиск, два ответа модели, вывод на экран."""
    top = search(embed_question(settings, question), records, vectors)

    print("\nНайденные фрагменты:")
    for place, (score, record) in enumerate(top, start=1):
        print(f"\n{place}. {record['id']}  сходство {score:.3f}")
        print(f"   Источник: {record['source']}")
        print(f"   {record['text']}")

    fragments = [record for score, record in top]
    rag_input = build_rag_input(question, fragments)
    print("\n===== Текст запроса «С RAG» =====")
    print(rag_input)

    with_rag = describe_response(ask_model(settings, rag_input))
    without_rag = describe_response(ask_model(settings, question))
    print_answer("С RAG", with_rag)
    print_answer("Без RAG", without_rag)

    return {
        "question": question,
        "embedding_model": settings["embedding_model"],
        "llm_model": settings["llm_model"],
        "top": [{"id": record["id"], "score": score, "source": record["source"],
                 "text": record["text"]} for score, record in top],
        "rag_input": rag_input,
        "with_rag": with_rag,
        "without_rag": without_rag,
    }


def save_result(result: dict) -> Path:
    """Сохраняет результат в output/, чтобы не обращаться к модели повторно при написании отчёта."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"answer_{datetime.now():%Y%m%d_%H%M%S}.json"
    with open(path, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    return path


def main() -> None:
    settings = connect()
    records, vectors = load_index(INDEX_FILE)
    print(f"Индекс загружен: {len(records)} фрагментов, размерность {len(vectors[0])}")

    while True:
        question = input("\nВопрос (пустая строка — выход): ").strip()
        if not question:
            break
        try:
            result = answer_question(settings, records, vectors, question)
        except APIConnectionError as error:
            print(f"[подключение] Нет связи с {error.request.url} (включён ли VPN ЮФУ?): {error}")
            continue
        except APIStatusError as error:
            print(f"[запрос к {error.request.url}] Сервер вернул ошибку "
                  f"{error.status_code}: {error.message}")
            continue
        try:
            print(f"\nРезультат сохранён в {save_result(result)}")
        except OSError as error:
            print(f"[запись в {OUTPUT_DIR}] {error}")


if __name__ == "__main__":
    main()
