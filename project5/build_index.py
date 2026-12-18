"""Строит поисковый индекс для RAG.

Читает corpus.json, получает эмбеддинг каждого фрагмента и сохраняет index.json:
у каждой записи поля id, text, source и полный вектор embedding.
Фрагменты кодирует модель для документов (EMB_DOC_MODEL): у Яндекса документы и вопросы
кодируются разными моделями. Индекс нужно пересобрать, если изменился корпус,
модель эмбеддингов или правила подготовки текста.

Запуск из папки проекта:  python build_index.py
"""
import json
import os
import sys

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI

CORPUS_FILE = "corpus.json"
INDEX_FILE = "index.json"
BATCH_SIZE = 1  # Яндекс принимает в одном запросе эмбеддингов только один текст
CHECK_ID = "F58"  # знакомый фрагмент, по которому проверяем готовый индекс


def read_corpus(path: str) -> list[dict]:
    """Читает корпус и проверяет записи: id не повторяются, text и source не пустые."""
    with open(path, encoding="utf-8") as file:
        corpus = json.load(file)
    ids = [record["id"] for record in corpus]
    if len(ids) != len(set(ids)):
        raise ValueError("в корпусе есть повторяющиеся id")
    for record in corpus:
        if not record["text"].strip() or not record["source"].strip():
            raise ValueError(f"у записи {record['id']} пустой text или source")
    return corpus


def embed_batch(client: OpenAI, model: str, texts: list[str]) -> list[list[float]]:
    """Получает векторы для списка текстов одним запросом.

    Каждый элемент ответа содержит index — номер текста во входном списке, считая с нуля.
    Сортируем по index, чтобы i-й вектор точно относился к i-му отправленному тексту.
    """
    response = client.embeddings.create(model=model, input=texts, encoding_format="float")
    items = sorted(response.data, key=lambda item: item.index)
    if len(items) != len(texts):
        raise ValueError(f"отправлено текстов: {len(texts)}, получено векторов: {len(items)}")
    return [item.embedding for item in items]


def check_index(corpus_size: int) -> None:
    """Перечитывает index.json и печатает проверки из задания (шаг 3)."""
    with open(INDEX_FILE, encoding="utf-8") as file:
        records = json.load(file)
    dimensions = {len(record["embedding"]) for record in records}
    empty = [record["id"] for record in records if not record["embedding"]]
    example = next(record for record in records if record["id"] == CHECK_ID)
    print("Проверка индекса:")
    print(f"  записей в corpus.json: {corpus_size}, в index.json: {len(records)}")
    print(f"  размерности векторов: {dimensions}  (должно быть одно число)")
    print(f"  записи с пустым вектором: {empty if empty else 'нет'}")
    print(f"  {example['id']} | {example['source']}")
    print(f"  {example['text'][:150]}...")


def main() -> None:
    load_dotenv()
    try:
        base_url = os.environ["EMB_BASE_URL"]
        client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=base_url)
        model = os.environ["EMB_DOC_MODEL"]
    except KeyError as error:
        sys.exit(f"[настройки] В файле .env нет переменной {error}")

    try:
        corpus = read_corpus(CORPUS_FILE)
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as error:
        sys.exit(f"[чтение {CORPUS_FILE}] {error}")
    print(f"Прочитано фрагментов: {len(corpus)}")

    records = []
    try:
        test_vector = embed_batch(client, model, ["Проверка подключения"])[0]
        print(f"Подключение есть: {model}, координат в векторе: {len(test_vector)}")
        for start in range(0, len(corpus), BATCH_SIZE):
            batch = corpus[start:start + BATCH_SIZE]
            texts = [record["text"] for record in batch]
            vectors = embed_batch(client, model, texts)
            for record, vector in zip(batch, vectors):
                records.append({
                    "id": record["id"],
                    "text": record["text"],
                    "source": record["source"],
                    "embedding": vector,
                })
            if len(records) % 10 == 0 or len(records) == len(corpus):
                print(f"  получено векторов: {len(records)} из {len(corpus)}")
    except APIConnectionError as error:
        sys.exit(f"[подключение] Нет связи с {base_url} (есть ли интернет?): {error}")
    except APIStatusError as error:
        sys.exit(f"[запрос эмбеддингов] Сервер вернул ошибку {error.status_code}: {error.message}")
    except ValueError as error:
        sys.exit(f"[ответ модели эмбеддингов] {error}")

    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as file:
            json.dump(records, file, ensure_ascii=False)
    except OSError as error:
        sys.exit(f"[запись {INDEX_FILE}] {error}")
    print(f"Индекс сохранён в {INDEX_FILE}")
    check_index(len(corpus))


if __name__ == "__main__":
    main()
