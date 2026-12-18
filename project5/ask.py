"""RAG по корпусу Pro Git: находит три фрагмента, похожих на вопрос, и задаёт вопрос
модели дважды — с этими фрагментами («С RAG») и без них («Без RAG»).

Запуск из папки проекта (после python build_index.py):  python ask.py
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
TOP_K = 3                 # сколько фрагментов передаём модели
MAX_OUTPUT_TOKENS = 1500  # предел длины ответа
TOKEN_BUDGET = 4000       # запрос вместе с ответом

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
    """Читает .env и создаёт два клиента: эмбеддинги и языковая модель — на разных портах."""
    load_dotenv()
    try:
        key = os.environ["LLM_API_KEY"]
        return {
            "embedding_client": OpenAI(api_key=key, base_url=os.environ["EMBEDDING_BASE_URL"]),
            "embedding_model": os.environ["EMBEDDING_MODEL"],
            "llm_client": OpenAI(api_key=key, base_url=os.environ["LLM_BASE_URL"]),
            "llm_model": os.environ["LLM_MODEL"],
            "query_prefix": os.getenv("QUERY_PREFIX", ""),
        }
    except KeyError as error:
        sys.exit(f"[настройки] В файле .env нет переменной {error}")


def load_index(path: str) -> tuple[list[dict], list[np.ndarray]]:
    """Читает индекс один раз; векторы — массивы NumPy."""
    try:
        with open(path, encoding="utf-8") as file:
            records = json.load(file)
        return records, [np.array(record["embedding"]) for record in records]
    except (OSError, json.JSONDecodeError, KeyError) as error:
        sys.exit(f"[чтение {path}] {error}. Сначала запустите python build_index.py")


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def search(settings: dict, question: str, records: list[dict],
           vectors: list[np.ndarray]) -> list[tuple[float, dict]]:
    """Вектор вопроса (та же модель + QUERY_PREFIX) и TOP_K пар (оценка, запись)."""
    response = settings["embedding_client"].embeddings.create(
        model=settings["embedding_model"], input=[settings["query_prefix"] + question],
        encoding_format="float")
    question_vector = np.array(response.data[0].embedding)
    results = [(cosine_similarity(question_vector, vector), record)
               for record, vector in zip(records, vectors)]
    results.sort(key=lambda pair: pair[0], reverse=True)  # по полным значениям
    return results[:TOP_K]


def build_rag_input(question: str, fragments: list[dict]) -> str:
    """Подписанные фрагменты, разделённые ---, и вопрос."""
    labelled = [f'[{fragment["id"]}] {fragment["text"]}' for fragment in fragments]
    return ("Фрагменты из книги Pro Git:\n\n" + "\n\n---\n\n".join(labelled)
            + f"\n\n---\n\nВопрос: {question}")


def ask_model(settings: dict, user_input: str) -> dict:
    """Один независимый запрос (без previous_response_id) и проверка статуса и токенов."""
    response = settings["llm_client"].responses.create(
        model=settings["llm_model"], instructions=INSTRUCTIONS, input=user_input,
        max_output_tokens=MAX_OUTPUT_TOKENS, temperature=0,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}})  # без «рассуждений» Qwen3
    info = {"status": response.status, "text": response.output_text, "warnings": []}
    if response.status != "completed":
        info["warnings"].append(f"ответ не завершён: {response.incomplete_details}")
    if response.usage is not None:
        info["input_tokens"] = response.usage.input_tokens
        info["output_tokens"] = response.usage.output_tokens
        info["total_tokens"] = response.usage.total_tokens
        if info["total_tokens"] > TOKEN_BUDGET:
            info["warnings"].append(f"запрос с ответом занял больше {TOKEN_BUDGET} токенов")
    return info


def print_answer(title: str, info: dict) -> None:
    tokens = (f"токены: запрос {info['input_tokens']}, ответ {info['output_tokens']}, "
              f"всего {info['total_tokens']}" if "total_tokens" in info
              else "сервер не сообщил расход токенов")
    print(f"\n===== {title} =====\n{info['text']}\n(статус: {info['status']}; {tokens})")
    for warning in info["warnings"]:
        print(f"ВНИМАНИЕ: {warning}")


def answer_question(settings: dict, records: list[dict], vectors: list[np.ndarray],
                    question: str) -> dict:
    """Поиск, печать тройки, два ответа модели. Возвращает всё для сохранения."""
    top = search(settings, question, records, vectors)
    print("\nНайденные фрагменты:")
    for place, (score, record) in enumerate(top, start=1):
        print(f"\n{place}. {record['id']}  сходство {score:.3f}\n"
              f"   Источник: {record['source']}\n   {record['text']}")
    rag_input = build_rag_input(question, [record for score, record in top])
    print(f"\n===== Текст запроса «С RAG» =====\n{rag_input}")
    with_rag = ask_model(settings, rag_input)
    without_rag = ask_model(settings, question)
    print_answer("С RAG", with_rag)
    print_answer("Без RAG", without_rag)
    return {"question": question, "embedding_model": settings["embedding_model"],
            "llm_model": settings["llm_model"],
            "top": [{"id": record["id"], "score": score, "source": record["source"],
                     "text": record["text"]} for score, record in top],
            "rag_input": rag_input, "with_rag": with_rag, "without_rag": without_rag}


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
            OUTPUT_DIR.mkdir(exist_ok=True)
            path = OUTPUT_DIR / f"answer_{datetime.now():%Y%m%d_%H%M%S}.json"
            path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\nРезультат сохранён в {path}")
        except APIConnectionError as error:
            print(f"[подключение] Нет связи с {error.request.url} (включён ли VPN ЮФУ?): {error}")
        except APIStatusError as error:
            print(f"[запрос к {error.request.url}] Сервер вернул ошибку "
                  f"{error.status_code}: {error.message}")
        except OSError as error:
            print(f"[запись в {OUTPUT_DIR}] {error}")


if __name__ == "__main__":
    main()
