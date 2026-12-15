"""Собирает научную статью (часть 2) и рецензию (часть 3) из Markdown в .docx
в оформлении образцов: Times New Roman 14, интервал 1,5, поля 30/15/20/20 мм,
абзацный отступ 1,25 см, выравнивание по ширине, номера страниц внизу по центру.

Разметка сверх обычного Markdown:
  ::right текст    — строка по правому краю без отступа (автор, организация);
  ::center текст   — строка по центру без отступа (шапка рецензии);
  ::noindent текст — абзац без красной строки (подпись рецензента);
  ::date текст     — то же с отбивкой сверху (дата и подпись);
  ### Подзаголовок — курсивная подрубрика с отступом («Существенные замечания:»);
  Таблица N — ...  — подпись к таблице над таблицей.

Запуск: python3 tools/sci_to_docx.py part2_nauchnaya_statya.md 2_Nauchnaya_statya.docx
"""
import re
import sys

from docx.enum.text import WD_ALIGN_PARAGRAPH

from md_to_docx import FONT, Document, Mm, Pt, add_runs, add_table, page_number_footer, para, qn

J, R, C, L = (WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.RIGHT,
              WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT)


def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin, sec.right_margin = Mm(30), Mm(15)
    sec.top_margin, sec.bottom_margin = Mm(20), Mm(20)
    page_number_footer(sec)
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(14)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    return doc


def convert(md_path, out_path):
    lines = open(md_path, encoding="utf-8").read().split("\n")
    doc = new_document()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if not line:
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(doc, rows)
            continue
        m = re.match(r"::(\w+) (.*)", line)
        if m:
            kind, text = m.groups()
            last_in_block = not nxt.startswith("::" + kind)
            if kind == "right":
                para(doc, text, align=R, indent=False, space_after=12 if last_in_block else 0)
            elif kind == "center":
                para(doc, text, align=C, indent=False, space_after=12 if last_in_block else 0)
            elif kind == "noindent":
                para(doc, text, align=J, indent=False)
            elif kind == "date":
                para(doc, text, align=L, indent=False, space_before=12)
            else:
                raise SystemExit(f"неизвестная разметка: {line}")
        elif line.startswith("# "):
            para(doc, line[2:], align=C, indent=False, bold=True, space_after=12)
        elif line.startswith("## "):
            para(doc, line[3:], align=J, bold=True, space_before=12, space_after=6, keep_next=True)
        elif line.startswith("### "):
            para(doc, line[4:], align=J, italic=True, keep_next=True)
        elif re.match(r"Таблица \d+ — ", line):
            para(doc, line, align=L, indent=False, space_before=6, space_after=3, keep_next=True)
        elif line.startswith("**Ключевые слова:**"):
            para(doc, line, space_after=12)
        else:
            para(doc, line)
        i += 1
    doc.save(out_path)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
