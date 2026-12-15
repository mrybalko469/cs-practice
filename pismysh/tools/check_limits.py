"""Проверка текстов проекта по ограничениям из методических рекомендаций.

Запуск из папки pismysh: python3 tools/check_limits.py
"""
import re

WORD = r"[А-Яа-яЁёA-Za-z0-9][А-Яа-яЁёA-Za-z0-9\-]*"
SENT_END = re.compile(r"(?<=[.!?…])[»”\"]?\s+(?=[«\"]?[А-ЯЁA-Z0-9—])")
ABBR = ("г.", "т. е.", "т. д.", "и др.", "Э.", "М.", "А.", "Р.", "С.", "Х.", "Дж.", "И.", "Ю.", "В.", "П.", "табл.")


def words(s):
    return re.findall(WORD, re.sub(r"[#*>|_]", " ", s))


def sentences(s):
    s = re.sub(r"\*+", "", s).strip()
    for a in ABBR:
        s = s.replace(a + " ", a.replace(".", "§") + " ")
    return [x for x in SENT_END.split(s) if x.strip()]


def plain(s):
    """Текст без разметки Markdown — для подсчёта знаков с пробелами."""
    s = re.sub(r"^::\w+ ", "", s, flags=re.M)
    s = re.sub(r"^#+ ", "", s, flags=re.M)
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"^\|[-| ]+\|$", "", s, flags=re.M)          # строка-разделитель таблицы
    s = re.sub(r"^\| ?| ?\|$", "", s, flags=re.M)
    s = s.replace(" | ", " ")
    s = re.sub(r"\n{2,}", "\n", s)
    return s.strip()


def ok(flag):
    return "OK " if flag else "НЕТ"


def part1():
    t = open("part1_popular_article.md", encoding="utf-8").read()
    main = t.split("\n---\n")[1]
    title = re.search(r"^# (.+)$", main, re.M).group(1)
    sub = re.search(r"^\*([^*].+)\*$", main, re.M).group(1)
    lead = re.search(r"^\*\*(В апреле.+)\*\*$", main, re.M).group(1)
    body_lines = [l for l in main.split("\n") if l and not l.startswith(("#", ">", "*Нейро", "Текст:", "- ", "**В этой"))]
    no_epi = "\n".join(l for l in main.split("\n") if not l.startswith(">"))
    no_box = re.sub(r"\*\*В этой статье.*?(?=\n## 01)", "", no_epi, flags=re.S)
    n_main = len(words(no_box))
    print("ЧАСТЬ 1. Популярная статья")
    print(f"  {ok(5 <= len(words(title)) <= 9)} заголовок 5–9 слов: {len(words(title))} («{title}»)")
    print(f"  {ok(1 <= len(sentences(sub)) <= 2)} подзаголовок 1–2 предложения: {len(sentences(sub))}")
    print(f"  {ok(2 <= len(sentences(lead)) <= 4)} лид 2–4 предложения: {len(sentences(lead))}")
    print(f"  {ok(600 <= n_main <= 1000)} объём 600–1000 слов: {n_main} (с эпиграфами и врезкой «Вы узнаете»: {len(words(main))})")
    bad = []
    for l in body_lines:
        n = len(sentences(l))
        if not 3 <= n <= 6:
            bad.append((n, l[:70]))
    print(f"  {ok(not bad)} абзацы 3–6 предложений: вне диапазона {len(bad)} из {len(body_lines)}")
    for n, l in bad:
        print(f"       {n} предл.: {l}…")
    cl = [c for c in ("таким образом", "подводя итог") if c in main.lower()]
    print(f"  {ok(not cl)} нет клише «таким образом», «подводя итог»: {cl or 'нет'}")


def part2():
    t = open("part2_nauchnaya_statya.md", encoding="utf-8").read()
    title = re.search(r"^# (.+)$", t, re.M).group(1)
    abstract = re.search(r"\*\*Аннотация\.\*\* (.+)", t).group(1)
    kw = re.search(r"\*\*Ключевые слова:\*\* (.+)", t).group(1).rstrip(".").split(";")
    body = t.split("## Введение")[1].split("## Список литературы")[0]
    intro = body.split("## 1.")[0]
    concl = body.split("## Заключение")[1]
    body_full = "## Введение" + body
    n = len(plain(body_full))
    ni, nc = len(plain("Введение" + intro)), len(plain("Заключение" + concl))
    refs = re.findall(r"^(\d+)\. ", t.split("## Список литературы")[1], re.M)
    cited = set()
    for grp in re.findall(r"\[([\d;,–\- ]+)\]", body):
        for part in re.split(r"[;,]", grp):
            part = part.strip()
            if re.match(r"\d+[–-]\d+", part):
                a, b = map(int, re.split(r"[–-]", part))
                cited.update(range(a, b + 1))
            elif part:
                cited.add(int(part))
    first_order = []
    for grp in re.findall(r"\[([\d;,–\- ]+)\]", body):
        for part in re.split(r"[;,]", grp):
            part = part.strip()
            nums = range(*(lambda a, b: (a, b + 1))(*map(int, re.split(r"[–-]", part)))) if re.match(r"\d+[–-]\d+", part) else [int(part)]
            for x in nums:
                if x not in first_order:
                    first_order.append(x)
    heads = re.findall(r"^## (.+)$", t, re.M)
    print("ЧАСТЬ 2. Научная статья")
    print(f"  {ok(len(words(title)) <= 15)} заголовок не более 12–15 слов: {len(words(title))}")
    print(f"  {ok(150 <= len(words(abstract)) <= 250)} аннотация 150–250 слов: {len(words(abstract))}")
    print(f"  {ok(5 <= len(kw) <= 8)} ключевых слов 5–8: {len(kw)}")
    print(f"  {ok(5000 <= n <= 8000)} объём 5000–8000 знаков с пробелами (без аннотации и литературы): {n}")
    print(f"  {ok(0.10 <= ni / n <= 0.15)} введение 10–15 %: {ni} зн. = {ni / n:.1%}")
    print(f"  {ok(0.08 <= nc / n <= 0.12)} заключение 8–12 %: {nc} зн. = {nc / n:.1%}")
    print(f"  {ok(cited == set(map(int, refs)))} все источники списка процитированы и наоборот: в списке {len(refs)}, в тексте {sorted(cited)}")
    print(f"  {ok(first_order == sorted(first_order))} нумерация по порядку первого упоминания: {first_order}")
    print(f"  {ok(all(not h.endswith('.') for h in heads))} заголовки разделов без точки")
    print(f"  {ok('табл. 1' in body and 'Таблица 1 —' in body)} таблица пронумерована, подписана, на неё есть ссылка")
    bad = [w for w in ("очевидно", "бесспорно") if w in body.lower()]
    print(f"  {ok(not bad)} нет «очевидно», «бесспорно»: {bad or 'нет'}")


def part3():
    try:
        t = open("part3_recenziya.md", encoding="utf-8").read()
    except FileNotFoundError:
        print("ЧАСТЬ 3. Рецензия — файла пока нет")
        return
    n = len(words(t))
    print("ЧАСТЬ 3. Рецензия")
    print(f"  {ok(600 <= n <= 1200)} объём 600–1200 слов: {n}")
    need = ["Библиографическое описание", "Краткое изложение содержания", "Актуальность", "Новизна",
            "Достоинства", "Недостатки и замечания", "Существенные замечания", "Частные замечания",
            "Заключение рецензента", "Рецензент:"]
    miss = [x for x in need if x not in t]
    print(f"  {ok(not miss)} все разделы по методичке: {miss or 'есть'}")
    summary = t.split("## Краткое изложение содержания")[1].split("##")[0]
    ns = len(sentences(summary.strip()))
    print(f"  {ok(3 <= ns <= 5)} краткое изложение 3–5 предложений: {ns}")


if __name__ == "__main__":
    part1()
    print()
    part2()
    print()
    part3()
