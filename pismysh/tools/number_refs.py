"""Нумерует ссылки [@ключ] по порядку первого упоминания и собирает список литературы.

Запуск: python3 tools/number_refs.py part2_nauchnaya_statya.src.md part2_nauchnaya_statya.md
"""
import re
import sys


def compress(nums):
    """[5, 6, 7, 9] -> '5–7; 9' (диапазон — от трёх подряд идущих номеров)."""
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append(f"{nums[i]}–{nums[j]}")
            i = j + 1
        else:
            out.append(str(nums[i]))
            i += 1
    return "; ".join(out)


def main(src, dst):
    text = open(src, encoding="utf-8").read()
    body, refs_block = text.split("## Список литературы")
    refs = dict(re.findall(r"^@(\w+): (.+)$", refs_block, re.M))
    order = []
    for group in re.findall(r"\[(@[^\]]+)\]", body):
        for key in re.findall(r"@(\w+)", group):
            if key not in refs:
                sys.exit(f"нет источника для ключа @{key}")
            if key not in order:
                order.append(key)
    unused = set(refs) - set(order)
    if unused:
        sys.exit(f"источники не процитированы: {sorted(unused)}")
    num = {k: i + 1 for i, k in enumerate(order)}
    body = re.sub(r"\[(@[^\]]+)\]", lambda m: "[" + compress(num[k] for k in re.findall(r"@(\w+)", m.group(1))) + "]", body)
    lst = "\n".join(f"{num[k]}. {refs[k]}" for k in order)
    open(dst, "w", encoding="utf-8").write(body + "## Список литературы\n\n" + lst + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
