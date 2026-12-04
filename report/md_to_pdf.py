"""Turn the tutorial Markdown files into PDFs in the same black-and-white style as the report.

    python report/md_to_pdf.py BUILD_TUTORIAL.md TUTORIAL.md

Handles what the tutorials use: headings, paragraphs, bullet and numbered lists, tables,
code blocks, **bold**, `code` and horizontal rules.
"""

import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (HRFlowable, KeepTogether, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

F = "C:/Windows/Fonts/"
for name, file in [("Sans", "arial.ttf"), ("SansB", "arialbd.ttf"), ("Black", "ariblk.ttf"),
                   ("Mono", "consola.ttf"), ("MonoB", "consolab.ttf")]:
    pdfmetrics.registerFont(TTFont(name, F + file))
addMapping("Sans", 0, 0, "Sans"); addMapping("Sans", 1, 0, "SansB")
addMapping("Mono", 0, 0, "Mono"); addMapping("Mono", 1, 0, "MonoB")

BLACK, G1 = colors.black, colors.HexColor("#efefef")
MARGIN = 16 * mm
W = A4[0] - 2 * MARGIN
S = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.6, leading=13.4, spaceAfter=5, alignment=TA_LEFT),
    "li": ParagraphStyle("li", fontName="Sans", fontSize=9.6, leading=13.2, leftIndent=12, bulletIndent=2,
                         spaceAfter=2),
    "h1": ParagraphStyle("h1", fontName="Black", fontSize=20, leading=24, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Black", fontSize=12.5, leading=16, textColor=colors.white),
    "h3": ParagraphStyle("h3", fontName="SansB", fontSize=10.5, leading=14, spaceBefore=6, spaceAfter=3),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=7.6, leading=9.6),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.6, leading=11),
    "head": ParagraphStyle("head", fontName="MonoB", fontSize=7.6, leading=10, textColor=colors.white),
}


def inline(text):
    t = escape(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<font name='Mono' size='8.6'>\1</font>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", t)
    return t


def h2(text):
    t = Table([[Paragraph(inline(text).upper(), S["h2"])]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLACK), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    return [Spacer(1, 8), t, Spacer(1, 6)]


def code_block(lines):
    t = Table([[Preformatted("\n".join(lines), S["code"])]], colWidths=[W])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, BLACK), ("BACKGROUND", (0, 0), (-1, -1), G1),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                           ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    t.spaceAfter = 6
    return t


def table(rows):
    n = len(rows[0])
    widths = [W * 0.34] + [W * 0.66 / (n - 1)] * (n - 1) if n > 1 else [W]
    data = [[Paragraph(inline(c).upper() if i == 0 else inline(c), S["head" if i == 0 else "cell"]) for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, BLACK), ("INNERGRID", (0, 0), (-1, -1), 0.5, BLACK),
                           ("BACKGROUND", (0, 0), (-1, 0), BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
                          + [("BACKGROUND", (0, r), (-1, r), G1) for r in range(2, len(rows), 2)]))
    t.spaceAfter = 6
    return t


def convert(md_path: Path) -> Path:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    story, i, title = [], 0, md_path.stem
    para = []

    def flush():
        if para:
            story.append(Paragraph(inline(" ".join(para)), S["body"]))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            story.append(code_block(block))
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            story.append(table(rows))
            continue
        elif s.startswith("# "):
            flush()
            title = s[2:]
            story.append(Paragraph(inline(title), S["h1"]))
            story.append(HRFlowable(width="100%", thickness=3, color=BLACK, spaceAfter=8))
        elif s.startswith("## "):
            flush()
            story += h2(s[3:])
        elif s.startswith("### "):
            flush()
            story.append(Paragraph(inline(s[4:]), S["h3"]))
        elif s == "---":
            flush()
        elif re.match(r"^\s*([-*]|\d+\.)\s+", line):
            flush()
            m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", line)
            indent = len(m.group(1)) // 2
            bullet = "\u25a0" if m.group(2) in "-*" else m.group(2)
            st = ParagraphStyle("li2", parent=S["li"], leftIndent=12 + 12 * indent, bulletIndent=2 + 12 * indent,
                                bulletFontName="Sans", bulletFontSize=7 if bullet == "\u25a0" else 9.6)
            story.append(Paragraph(inline(m.group(3)), st, bulletText=bullet))
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()

    out = md_path.with_suffix(".pdf")

    def on_page(c, doc):
        c.saveState()
        c.setFont("MonoB", 7)
        c.drawString(MARGIN, 10 * mm, f"{title.upper()} / MUHAMMAD FAWAD UL HAQ / SE-008")
        c.drawRightString(A4[0] - MARGIN, 10 * mm, f"P. {doc.page:02d}")
        c.setLineWidth(1.2)
        c.line(MARGIN, 13 * mm, A4[0] - MARGIN, 13 * mm)
        c.restoreState()

    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=15 * mm,
                      bottomMargin=18 * mm, title=title, author="Muhammad Fawad Ul Haq").build(
        story, onFirstPage=on_page, onLaterPages=on_page)
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:] or ["BUILD_TUTORIAL.md", "TUTORIAL.md"]:
        print("Saved", convert(Path(arg)))
