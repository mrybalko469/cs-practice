"""Собирает part1_popular_article.md в .docx в оформлении остальных частей проекта:
Times New Roman 14, интервал 1,5, поля 30/15/20/20 мм, абзацный отступ 1,25 см.

Запуск: python3 tools/md_to_docx.py part1_popular_article.md 1_Populyarnaya_statya.docx
"""
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt

FONT = "Times New Roman"


def set_font(run, size=14, bold=None, italic=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_runs(par, text, size=14, italic=False, bold=False):
    """Текст с разметкой **жирный** и *курсив*."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            set_font(par.add_run(part[2:-2]), size, bold=True, italic=italic)
        elif part.startswith("*"):
            set_font(par.add_run(part[1:-1]), size, bold=bold, italic=True)
        else:
            set_font(par.add_run(part), size, bold=bold, italic=italic)


def para(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, size=14, italic=False, bold=False,
         space_before=0, space_after=0, keep_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = 1.5
    pf.first_line_indent = Cm(1.25) if indent else Cm(0)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_next
    if text:
        add_runs(p, text, size=size, italic=italic, bold=bold)
    return p


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)
    set_font(run, 12)


def add_table(doc, rows):
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, cell_text in enumerate(row):
            cell = table.cell(i, j)
            cp = cell.paragraphs[0]
            cp.paragraph_format.line_spacing = 1.0
            if i == 0:
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(cp, cell_text, size=12, bold=(i == 0))
    para(doc, "", indent=False)


def convert(md_path, out_path):
    lines = open(md_path, encoding="utf-8").read().split("\n")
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

    i = 0
    epigraph = []
    while i < len(lines):
        line = lines[i].rstrip()
        # эпиграф: строки, начинающиеся с ">"
        if line.startswith(">"):
            epigraph.append(line.lstrip("> ").strip())
            i += 1
            if i < len(lines) and lines[i].startswith(">"):
                continue
            for k, e in enumerate(epigraph):
                para(doc, e, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False, size=12, italic=(k == 0),
                     space_after=6 if k == len(epigraph) - 1 else 0, keep_next=True)
            epigraph = []
            continue
        if not line or line == "---":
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
        if line.startswith("# Часть"):
            para(doc, line[2:], align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, bold=True, space_after=6)
        elif line.startswith("# "):
            para(doc, line[2:].upper(), align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, bold=True,
                 space_before=12, space_after=6)
        elif line.startswith("## "):
            para(doc, line[3:], align=WD_ALIGN_PARAGRAPH.LEFT, indent=False, bold=True,
                 space_before=12, space_after=6, keep_next=True)
        elif line.startswith("- "):
            para(doc, "– " + line[2:], indent=True)
        elif re.match(r"\d+\. ", line):
            para(doc, line, indent=True)
        elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            para(doc, line[1:-1], align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, italic=True, space_after=6)
        elif line.startswith("Текст:"):
            para(doc, line, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=False, size=12, space_after=12)
        elif re.match(r"\*\*[^*]+:\*\* .+", line) and line.count("**") == 2:
            # строки паспорта: «**Издание:** …»
            para(doc, line, align=WD_ALIGN_PARAGRAPH.LEFT, indent=False, size=12)
        else:
            para(doc, line)
        i += 1
    doc.save(out_path)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
