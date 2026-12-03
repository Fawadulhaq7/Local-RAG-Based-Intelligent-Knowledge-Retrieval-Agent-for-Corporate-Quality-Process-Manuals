"""Build the progress report PDF (Steps 1 to 9).

Every code snippet is read from the real source files and every result table is read from
results/, so the report always matches the repository.

Run from the project folder:
    python -m report.make_report
Output:
    report/Progress_Report_Muhammad_Fawad_Ul_Haq.pdf
"""

import ast
import textwrap
import csv
import json
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph,
                                Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle)

OUT_DIR = Path("report")
PDF = OUT_DIR / "Progress_Report_Muhammad_Fawad_Ul_Haq.pdf"
FIG = OUT_DIR / "figures"

STUDENT = "Muhammad Fawad Ul Haq"
STUDENT_ID = "SE-008 (2025-26)"
COURSE = "Natural Language Processing"
INSTRUCTOR = "Dr. Affan Alim"
DEPT = "Department of Computer Science, NED University"
TITLE = "Local RAG-Based Intelligent Knowledge Retrieval Agent for Corporate Quality Process Manuals"
REPO = "github.com/Fawadulhaq7/Local-RAG-Based-Intelligent-Knowledge-Retrieval-Agent-for-Corporate-Quality-Process-Manuals"
DATE = "3 December 2026"

# ---------- brutalist palette: black, white, greys only ----------
BLACK = colors.black
WHITE = colors.white
G1 = colors.HexColor("#EDEDED")    # code background
G2 = colors.HexColor("#BDBDBD")    # secondary fills
G3 = colors.HexColor("#6B6B6B")    # secondary text

for name, file in [("Sans", "arial.ttf"), ("Sans-Bold", "arialbd.ttf"), ("Black", "ariblk.ttf"),
                   ("Mono", "consola.ttf"), ("Mono-Bold", "consolab.ttf")]:
    pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{file}"))

S = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.6, leading=13.4, alignment=TA_LEFT,
                           spaceAfter=5),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=8, leading=10.5, textColor=G3),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.4, leading=10.6),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=8.4, leading=10.6),
    "head": ParagraphStyle("head", fontName="Mono-Bold", fontSize=8.2, leading=10.4, textColor=WHITE),
    "h1": ParagraphStyle("h1", fontName="Black", fontSize=19, leading=22, spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=11.5, leading=14, spaceBefore=8, spaceAfter=4),
    "label": ParagraphStyle("label", fontName="Mono-Bold", fontSize=8, leading=10, spaceBefore=6,
                            spaceAfter=3),
    "bullet": ParagraphStyle("bullet", fontName="Sans", fontSize=9.6, leading=13.4, leftIndent=14,
                             bulletIndent=2, spaceAfter=3),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=7.1, leading=8.9, backColor=G1,
                           borderColor=BLACK, borderWidth=0, borderPadding=(5, 6, 5, 6),
                           leftIndent=6, rightIndent=6, spaceBefore=6, spaceAfter=10),
}

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


# ---------- small builders ----------
def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="\u25A0") for t in items]


def code(path: str, name: str | None = None, start: str | None = None, end: str | None = None,
         drop_docstring: bool = True) -> list:
    """Real code from the repository: a function/class by name, or the lines between two markers."""
    src = Path(path).read_text(encoding="utf-8")
    if name:
        tree = ast.parse(src)
        node = next(n for n in ast.walk(tree)
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
        lines = src.splitlines()[node.lineno - 1: node.end_lineno]
        if drop_docstring and isinstance(node, ast.FunctionDef) and ast.get_docstring(node):
            d = node.body[0]
            cut = set(range(d.lineno - node.lineno, d.end_lineno - node.lineno + 1))
            lines = [l for i, l in enumerate(lines) if i not in cut]
        text = textwrap.dedent("\n".join(lines))
    else:
        lines = src.splitlines()
        i = next(k for k, l in enumerate(lines) if start in l)
        j = next(k for k, l in enumerate(lines[i + 1:], start=i + 1) if end in l) if end else i
        text = textwrap.dedent("\n".join(lines[i: j + 1]))
    caption = P(f"{path}" + (f" :: {name}()" if name else ""), "label")
    return [caption, Preformatted(text, S["code"])]


def table(rows, widths, header=True, bold_first_col=False, zebra=False):
    data = []
    for r_i, row in enumerate(rows):
        cells = []
        for c_i, v in enumerate(row):
            if header and r_i == 0:
                cells.append(Paragraph(escape(str(v)).upper(), S["head"]))
            else:
                st = "cellb" if bold_first_col and c_i == 0 else "cell"
                cells.append(Paragraph(str(v), S[st]))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("BOX", (0, 0), (-1, -1), 1.6, BLACK),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, BLACK),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), BLACK))
    if zebra:
        for r in range(1 if header else 0, len(rows)):
            if r % 2 == 0:
                style.append(("BACKGROUND", (0, r), (-1, r), G1))
    t.setStyle(TableStyle(style))
    t.spaceAfter = 8
    return t


def f2(x) -> str:
    """Two decimals, rounding halves up (0.565 -> 0.57, matching hits / n)."""
    return f"{float(x) + 1e-9:.2f}"


def step_header(num: int, title: str, proposal: str):
    """Black bar with a big step number: the brutalist section marker."""
    bar = Table([[Paragraph(f"{num:02d}", ParagraphStyle("n", fontName="Black", fontSize=24, leading=26,
                                                         textColor=WHITE)),
                  Paragraph(title.upper(), ParagraphStyle("t", fontName="Black", fontSize=14, leading=17,
                                                          textColor=WHITE))]],
                colWidths=[20 * mm, CONTENT_W - 20 * mm])
    bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLACK),
                             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                             ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    tag = Table([[Paragraph(f"PROPOSAL LINK: {escape(proposal)}", S["label"])]], colWidths=[CONTENT_W])
    tag.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.6, BLACK), ("TOPPADDING", (0, 0), (-1, -1), 0),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return [CondPageBreak(70 * mm), Spacer(1, 6), bar, tag, Spacer(1, 6)]


def section(title: str):
    t = Table([[Paragraph(title.upper(), S["h1"])]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 3, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return [CondPageBreak(60 * mm), Spacer(1, 10), t, Spacer(1, 6)]


def stat_tiles(items):
    cells = [[Paragraph(v, ParagraphStyle("v", fontName="Black", fontSize=21, leading=24)) for v, _ in items],
             [Paragraph(l.upper(), S["label"]) for _, l in items]]
    w = CONTENT_W / len(items)
    t = Table(cells, colWidths=[w] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 2.2, BLACK), ("INNERGRID", (0, 0), (-1, -1), 0, WHITE),
                           ("LINEAFTER", (0, 0), (-2, -1), 1.2, BLACK), ("TOPPADDING", (0, 0), (-1, 0), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
    return t


def pipeline_drawing():
    """Ingest -> ... -> Evaluate as heavy black boxes."""
    steps = [("INGEST", "1"), ("CLEAN", "2"), ("CHUNK", "3"), ("INDEX", "4, 6"),
             ("RETRIEVE", "7"), ("GENERATE", "8, 9"), ("EVALUATE", "5, 7, 10+")]
    w, h, gap = 58, 40, 14
    d = Drawing(CONTENT_W, 92)
    x0 = (CONTENT_W - (len(steps) * w + (len(steps) - 1) * gap)) / 2
    for i, (name, nums) in enumerate(steps):
        x = x0 + i * (w + gap)
        fill = BLACK if name in ("RETRIEVE", "GENERATE") else WHITE
        txt = WHITE if fill == BLACK else BLACK
        d.add(Rect(x, 40, w, h, strokeColor=BLACK, strokeWidth=2.2, fillColor=fill))
        d.add(String(x + w / 2, 63, name, fontName="Mono-Bold", fontSize=7.4, fillColor=txt, textAnchor="middle"))
        d.add(String(x + w / 2, 50, f"step {nums}", fontName="Mono", fontSize=6.4, fillColor=txt,
                     textAnchor="middle"))
        if i < len(steps) - 1:
            ax = x + w
            d.add(Line(ax + 1, 60, ax + gap - 4, 60, strokeColor=BLACK, strokeWidth=2))
            d.add(Polygon([ax + gap - 1, 60, ax + gap - 6, 63.5, ax + gap - 6, 56.5], fillColor=BLACK,
                          strokeColor=BLACK))
    d.add(String(x0, 22, "OFFLINE, ONCE PER CORPUS: steps 1 to 6", fontName="Mono", fontSize=7, fillColor=G3))
    d.add(String(x0, 10, "PER QUESTION, ON THE LAPTOP: retrieve 5 chunks, gate, prompt, local LLM, cited answer "
                         "or refusal", fontName="Mono", fontSize=7, fillColor=G3))
    return d


# ---------- data ----------
def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def corpus_rows():
    pages = [json.loads(l) for l in open("data/processed/pages_clean.jsonl", encoding="utf-8")]
    n_pages, n_words = Counter(), Counter()
    for p in pages:
        n_pages[p["doc"]] += 1
        n_words[p["doc"]] += len(p["text"].split())
    publisher = lambda d: d.split("_")[0]
    rows = [["document (file)", "publisher", "pages", "words"]]
    for d in sorted(n_pages):
        rows.append([escape(d), publisher(d), n_pages[d], f"{n_words[d]:,}"])
    rows.append(["<b>TOTAL: 13 documents</b>", "FDA, ICH, EU, WHO", f"<b>{sum(n_pages.values())}</b>",
                 f"<b>{sum(n_words.values()):,}</b>"])
    return rows


def make_figures():
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": "black",
                         "axes.linewidth": 1.4})

    # Figure 1: Recall@5 on the test split, black = 200-token chunks, grey = 450-token chunks
    summary = [r for r in read_csv("results/retrieval_summary.csv") if r["split"] == "test"]
    methods = ["bm25", "minilm", "bge", "hybrid_minilm", "hybrid_bge"]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    width = 0.38
    for j, (size, col) in enumerate([("200", "#000000"), ("450", "#9E9E9E")]):
        vals = [float(next(r["recall@5"] for r in summary if r["method"] == m and r["chunk_size"] == size))
                for m in methods]
        xs = [i + (j - 0.5) * width for i in range(len(methods))]
        bars = ax.bar(xs, vals, width, color=col, edgecolor="black", linewidth=1.2,
                      label=f"{size}-token chunks")
        ax.bar_label(bars, labels=[f2(v) for v in vals], fontsize=8, padding=2, fontweight="bold")
    ax.set_xticks(range(len(methods)), [m.upper() for m in methods], fontweight="bold")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Recall@5 (test, n = 23)")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "recall5.png", dpi=220)
    plt.close(fig)

    # Figure 2: dev similarities vs threshold
    dev = read_csv("results/threshold_dev.csv")
    thr = json.loads(Path("results/generation_settings.json").read_text())["min_similarity"]
    fig, ax = plt.subplots(figsize=(7.2, 1.9))
    for group in ("yes", "no"):
        pts = sorted((float(r["similarity"]), r["id"]) for r in dev if (r["answerable"] == "yes") == (group == "yes"))
        y = 1 if group == "yes" else 0
        for k, (s, qid) in enumerate(pts):
            ax.scatter(s, y, s=90, marker="s", color="black" if group == "yes" else "white",
                       edgecolor="black", linewidth=1.6, zorder=3)
            close = k > 0 and s - pts[k - 1][0] < 0.012
            ax.annotate(qid, (s, y), textcoords="offset points", xytext=(0, -15 if close else 8),
                        ha="center", fontsize=7.5, fontweight="bold")
    ax.axvline(thr, color="black", linestyle=(0, (4, 3)), linewidth=1.6)
    ax.text(thr - 0.003, 0.5, f"threshold {thr}", rotation=90, va="center", ha="right", fontsize=8)
    ax.set_yticks([0, 1], ["UNANSWERABLE", "ANSWERABLE"], fontweight="bold")
    ax.set_ylim(-0.8, 1.7)
    ax.set_xlim(0.57, 0.83)
    ax.set_xlabel("best cosine similarity (bge), dev split")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "threshold.png", dpi=220)
    plt.close(fig)


def fig(path, width_mm=170):
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    width = width_mm * mm
    return Image(str(path), width=width, height=width * h / w)


# ---------- page furniture ----------
def on_page(c, doc):
    c.saveState()
    c.setLineWidth(2.2)
    c.line(MARGIN, PAGE_H - 12 * mm, PAGE_W - MARGIN, PAGE_H - 12 * mm)
    c.setFont("Mono-Bold", 7)
    c.drawString(MARGIN, PAGE_H - 10.4 * mm, "LOCAL RAG AGENT FOR QUALITY PROCESS MANUALS / PROGRESS REPORT")
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 10.4 * mm, STUDENT.upper())
    c.setLineWidth(1)
    c.line(MARGIN, 12 * mm, PAGE_W - MARGIN, 12 * mm)
    c.setFont("Mono", 7)
    c.drawString(MARGIN, 8.4 * mm, f"{STUDENT_ID} / {COURSE.upper()} / {INSTRUCTOR.upper()}")
    c.setFont("Mono-Bold", 8)
    c.drawRightString(PAGE_W - MARGIN, 8.4 * mm, f"P. {doc.page:02d}")
    c.restoreState()


def on_cover(c, doc):
    c.saveState()
    c.setFillColor(BLACK)
    c.rect(0, PAGE_H - 118 * mm, PAGE_W, 118 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont("Mono-Bold", 9)
    c.drawString(MARGIN, PAGE_H - 22 * mm, "NLP COURSE PROJECT / PROGRESS REPORT / STEPS 1 TO 9")
    c.setFont("Black", 30)
    y = PAGE_H - 44 * mm
    for line in ["LOCAL RAG AGENT", "FOR QUALITY", "PROCESS MANUALS"]:
        c.drawString(MARGIN, y, line)
        y -= 12.5 * mm
    c.setFont("Sans", 10)
    c.drawString(MARGIN, PAGE_H - 96 * mm, "Retrieval-augmented question answering over public GMP manuals,")
    c.drawString(MARGIN, PAGE_H - 101.5 * mm, "running fully on a CPU laptop, with citations and refusals.")
    c.setFillColor(BLACK)
    c.setLineWidth(1)
    c.line(MARGIN, 12 * mm, PAGE_W - MARGIN, 12 * mm)
    c.setFont("Mono", 7)
    c.drawString(MARGIN, 8.4 * mm, "Generated from the repository by report/make_report.py")
    c.restoreState()


# ---------- the document ----------
def build():
    make_figures()
    test = sorted((r for r in read_csv("results/retrieval_summary.csv") if r["split"] == "test"),
                  key=lambda r: (-float(r["recall@5"]), -float(r["mrr@10"])))
    dev = [r for r in read_csv("results/retrieval_summary.csv") if r["split"] == "dev"]
    by_style = read_csv("results/retrieval_by_style.csv")
    questions = read_csv("eval/questions.csv")
    settings = json.loads(Path("results/generation_settings.json").read_text())
    story = []

    # ===== COVER =====
    story += [Spacer(1, 112 * mm)]
    story.append(table([
        ["Project", TITLE],
        ["Student", f"<b>{STUDENT}</b>"],
        ["Student ID", STUDENT_ID],
        ["Course", COURSE],
        ["Instructor", INSTRUCTOR],
        ["Department", DEPT],
        ["Date", DATE],
        ["Status", "<b>Steps 1 to 9 of 17 complete.</b> Retrieval study finished; generation pipeline built "
                   "and tested on the dev split. Full answer evaluation (Steps 10 to 13) next."],
        ["Code", escape(REPO)],
    ], [32 * mm, CONTENT_W - 32 * mm], header=False, bold_first_col=True))
    story.append(Spacer(1, 8))
    story.append(stat_tiles([("332", "pages, 13 docs"), ("40", "test questions"),
                             ("0.83", "best Recall@5"), ("2", "local LLMs")]))
    story.append(PageBreak())

    # ===== 0. SUMMARY =====
    story += section("Summary")
    story.append(P(
        "This report covers the first nine steps of the project: building the corpus, cleaning and chunking it, "
        "two kinds of retrieval, a labelled question set, the retrieval experiments, and the first version of the "
        "answer generator with two local LLMs. Everything runs on one CPU laptop (Intel Core i7 13th gen, 32 GB "
        "RAM, no GPU). No document or question leaves the machine."))
    story.append(P("<b>Key findings so far</b>", "h2"))
    story += bullets([
        "<b>Hybrid retrieval is best.</b> BM25 + bge fused with Reciprocal Rank Fusion, on 450-token chunks, put "
        "the correct page in the top 5 for <b>19 of 23</b> test questions (Recall@5 0.83, MRR 0.66). BM25 alone "
        "reached 16 of 23 (0.70).",
        "<b>The gain is not yet statistically significant.</b> An exact McNemar test gives p = 0.25. With 23 "
        "questions, three extra hits can happen by chance. This is reported honestly as a limitation.",
        "<b>bge beats MiniLM</b> at both chunk sizes (0.74 vs 0.57 and 0.65): same size and tokenizer, but trained "
        "for retrieval.",
        "<b>Question style matters most.</b> Literal questions are found 8 to 10 times out of 10 by every method. "
        "Scenario questions, which share few words with the manual, are found at most 2 times out of 3.",
        "<b>A similarity threshold alone cannot detect unanswerable questions.</b> An unanswerable dev question "
        "(0.745) looked more relevant than an answerable one (0.615). The LLM's own refusal rule is the real "
        "safeguard; both LLMs refused the two near-miss dev questions correctly.",
        "<b>The 7-question dev set is too small to pick a model.</b> The best setup on dev (MiniLM, 200 tokens) "
        "was the worst on test.",
    ])
    story.append(P("<b>Progress against the proposal</b>", "h2"))
    story.append(table([
        ["proposal phase", "steps", "status"],
        ["2. Corpus collection", "Corpus guide, download", "Done: 13 documents, 332 pages"],
        ["3. Ingestion and chunking", "1, 2, 3", "Done"],
        ["4. Retrieval", "4, 6", "Done: BM25, MiniLM, bge, ChromaDB"],
        ["5. Evaluation set", "5", "Done: 40 questions, checked against source text"],
        ["6. Retrieval experiments", "7", "Done: 10 setups, 3 metrics, significance test"],
        ["7. Generation", "8, 9", "Done: Ollama, 2 LLMs, citations, refusal gate"],
        ["8. Answer evaluation", "10 to 13", "Next: run all 40, hand scoring, RAGAS, error analysis"],
        ["9. Interface", "14", "To do: Gradio app"],
        ["10. Report and demo", "15 to 17", "To do"],
    ], [50 * mm, 34 * mm, CONTENT_W - 84 * mm], zebra=True))

    story.append(PageBreak())
    story += section("System pipeline")
    story.append(pipeline_drawing())
    story.append(Spacer(1, 4))
    story.append(table([
        ["layer", "choice", "why"],
        ["PDF text", "PyMuPDF", "Fast, keeps page numbers for citations"],
        ["Keyword search", "rank-bm25 (BM25Okapi, k1 = 1.5, b = 0.75)", "Strong classic baseline"],
        ["Embeddings", "all-MiniLM-L6-v2, bge-small-en-v1.5 (384 numbers each)",
         "Two small transformer encoders that run on CPU"],
        ["Vector store", "ChromaDB, HNSW index, cosine distance", "Local, persistent, no server"],
        ["Fusion", "Reciprocal Rank Fusion, k = 60", "Combines rankings without mixing score scales"],
        ["LLMs", "llama3.2:3b, qwen2.5:7b via Ollama, 4-bit", "Fully local; small vs medium model"],
        ["Evaluation", "Recall@3, Recall@5, MRR@10, McNemar; hand scoring and RAGAS next",
         "Retrieval and answers are scored separately"],
    ], [28 * mm, 70 * mm, CONTENT_W - 98 * mm], zebra=True))

    # ===== STEPS =====
    story += section("Work completed, step by step")

    # Step 1
    story += step_header(1, "Ingest: PDF to page text", "Feature 2 (Ingestion), Phase 3")
    story.append(P("Each PDF is opened with PyMuPDF and read page by page. Every page becomes one record that "
                   "keeps the file name and page number, because those two fields later become the citation."))
    story += code("src/ingest.py", "extract_pages")
    story.append(P("<b>Result:</b> 13 PDFs, <b>332 pages</b>, 114,851 words, saved to "
                   "<font name='Mono'>data/processed/pages.jsonl</font>."))
    story.append(table(corpus_rows(), [78 * mm, 30 * mm, 22 * mm, CONTENT_W - 130 * mm]))
    story.append(P("All documents are public: FDA and WHO texts and EU GMP guidelines. Licence notes are in "
                   "<font name='Mono'>data/SOURCES.md</font>.", "small"))

    # Step 2
    story += step_header(2, "Clean: remove headers, footers, page numbers", "Feature 2, Phase 3")
    story.append(P("PDF text contains repeated running headers, footers, page numbers, table-of-contents lines and, "
                   "in the CFR file, printer codes. A line is treated as a header or footer if it appears in the "
                   "top or bottom 4 lines of at least 30% of a document's pages, after digits are replaced by #. "
                   "Hyphenated line breaks (docu-/mentation) are joined."))
    story += code("src/clean.py", start="EDGE_LINES = 4", end="PRINTER_CODE = re.compile")
    story += code("src/clean.py", "find_repeated_lines")
    story.append(P("<b>Result:</b> 18,069 lines down to 12,940 (<b>28% of lines removed</b>) but only 4% of words "
                   "(114,851 to 110,270): the removed lines were short repeated noise. Two bugs were found and "
                   "fixed by inspecting the output: section numbers such as \u201c4.2\u201d in Annex 11 were "
                   "wrongly removed as headers, and 92 CFR printer-code lines were left mid-page."))

    # Step 3
    story += step_header(3, "Chunk: overlapping, sentence-aware pieces", "Feature 3 (Chunking), Phase 3")
    story.append(P("Pages are split into sentences, and sentences are packed into chunks up to a token limit, "
                   "counted with the same WordPiece tokenizer the embedding models use. Neighbouring chunks share "
                   "about 15% of their tokens, so a rule cut at a chunk border is still complete in one chunk. "
                   "Each chunk keeps the list of pages it spans."))
    story += code("src/chunk.py", "make_chunks")
    story.append(table([
        ["chunk size", "overlap", "chunks", "avg tokens", "longer than MiniLM reads (254)"],
        ["200 tokens", "30", "1,110", "176", "0"],
        ["450 tokens", "70", "438", "421", "430 (98%)"],
    ], [30 * mm, 22 * mm, 22 * mm, 26 * mm, CONTENT_W - 100 * mm]))
    story.append(P("The proposal planned about 300 and 800 tokens. These were changed to 200 and 450 because "
                   "MiniLM reads at most 256 tokens and bge at most 512; an 800-token chunk would be cut by both. "
                   "The 450 size is kept for MiniLM on purpose, to measure the effect of truncation.", "small"))

    # Step 4
    story += step_header(4, "BM25 keyword search (baseline)", "Feature 4 (Retrieval), Phase 4")
    story.append(P("BM25 scores a chunk by how often it contains the question's words, weighted by how rare each "
                   "word is (IDF), with a penalty for long chunks. The tokenizer keeps section numbers such as "
                   "\u201c211.192\u201d whole. A standard English stopword list removes question words such as "
                   "\u201cwhat\u201d and \u201cdoes\u201d, but <i>must</i>, <i>shall</i> and <i>may</i> are kept "
                   "because in regulations they carry meaning (removing them broke one test question)."))
    story += code("src/retrieve_bm25.py", start="TOKEN = re.compile")
    story += code("src/retrieve_bm25.py", "tokenize")
    story += code("src/retrieve_bm25.py", "BM25Retriever")
    story.append(P("<b>Observed weakness:</b> pages that <i>cite</i> \u00a7211.192 many times outrank the page "
                   "that <i>defines</i> it, because BM25 counts words and does not understand which page is the "
                   "source."))

    # Step 5
    story += step_header(5, "Evaluation set: 40 labelled questions", "Feature 7 (Evaluation), Phase 5")
    n = Counter((q["answerable"], q["split"]) for q in questions)
    styles = Counter(q["style"] for q in questions)
    story.append(P("Each question is labelled with the correct document and page(s), a short gold answer, a style "
                   "and a split. <b>Literal</b> questions reuse the manual's words, <b>paraphrased</b> questions "
                   "use other words, and <b>scenario</b> questions describe a workplace situation. Ten questions "
                   "are deliberately unanswerable, including near misses that use the corpus's vocabulary but ask "
                   "for a number the manuals never give. Ten questions form a <b>dev</b> split, the only one used "
                   "for tuning; the other 30 are the <b>test</b> split used for reported results."))
    story.append(table([
        ["", "answerable", "unanswerable", "total"],
        ["dev", n[("yes", "dev")], n[("no", "dev")], n[("yes", "dev")] + n[("no", "dev")]],
        ["test", n[("yes", "test")], n[("no", "test")], n[("yes", "test")] + n[("no", "test")]],
        ["styles", f"literal {styles['literal']}, paraphrased {styles['paraphrased']}, scenario {styles['scenario']}",
         "", "40"],
    ], [24 * mm, 62 * mm, 40 * mm, CONTENT_W - 126 * mm], bold_first_col=True))
    story.append(Spacer(1, 6))
    sample = [q for q in questions if q["id"] in ("Q12", "Q17", "Q31", "Q35")]
    story.append(table([["id", "question", "style", "label"]] + [
        [q["id"], escape(q["question"]), q["style"],
         (escape(q["doc"]) + " p." + q["pages"].replace(";", ", ")) if q["answerable"] == "yes"
         else "UNANSWERABLE: " + escape(q["notes"].replace("near miss: ", ""))]
        for q in sample], [11 * mm, 78 * mm, 21 * mm, CONTENT_W - 110 * mm], zebra=True))
    story.append(P("<b>Quality checks.</b> <font name='Mono'>eval/check_questions.py</font> validates every row "
                   "and measures word overlap between each question and its gold page: literal 67%, paraphrased "
                   "59%, scenario 26%, which confirms the styles really differ in difficulty. Every gold answer "
                   "was checked sentence by sentence against the page text, and every unanswerable question was "
                   "checked by searching the whole corpus. This audit fixed three labels (Q08 gained an "
                   "equivalent WHO source, Q23's answer spans pages 6 and 7, Q24's section numbers)."))
    story += code("eval/run_retrieval.py", "load_questions")

    # Step 6
    story += step_header(6, "Embeddings and the vector index", "Features 4 and 5, Phase 4")
    story.append(P("Each chunk is passed through a pretrained transformer encoder. Self-attention gives every "
                   "token a meaning in context; the token vectors are averaged into one vector of 384 numbers and "
                   "normalised to length 1. ChromaDB stores the vectors in an HNSW index for fast nearest-neighbour "
                   "search by cosine distance. bge expects an instruction prefix on questions only, never on "
                   "passages. The models are used as they are (inference only, no training)."))
    story += code("src/models.py", start="EMBEDDING_MODELS = {", end="}")
    story += code("src/embed_index.py", start="vectors = model.encode(", end=")")
    story += code("src/retrieve_dense.py", "search")
    story.append(table([
        ["collection", "chunks", "build time (CPU)"],
        ["minilm_200", "1,110", "22 s"], ["minilm_450", "438", "11 s"],
        ["bge_200", "1,110", "44 s"], ["bge_450", "438", "48 s"],
    ], [50 * mm, 40 * mm, CONTENT_W - 90 * mm]))

    # Step 7
    story += step_header(7, "Retrieval experiments", "Features 7 and 8, Phase 6")
    story.append(P("Ten setups (5 methods \u00d7 2 chunk sizes) are scored on the answerable questions. A result "
                   "counts as correct if any of its pages is a gold page. <b>Recall@k</b> is the share of questions "
                   "whose correct page is in the top k. <b>MRR@10</b> averages 1/rank of the first correct result "
                   "(0 if not in the top 10), so it rewards finding the page early. The two hybrid methods fuse "
                   "BM25 with one embedding model using Reciprocal Rank Fusion: each chunk scores "
                   "1/(60 + rank) in every list, and the scores are added. A paired exact <b>McNemar</b> test "
                   "checks whether the best setup is significantly better than BM25."))
    story += code("src/retrieve_hybrid.py", "rrf")
    story += code("eval/run_retrieval.py", "first_correct_rank")
    story += code("eval/run_retrieval.py", "mcnemar_p")
    story.append(P("<b>Test split results</b> (23 answerable questions, best first)", "h2"))
    story.append(table([["method", "chunk size", "Recall@3", "Recall@5", "MRR@10", "hits in top 5"]] + [
        [("<b>%s</b>" % r["method"]) if i == 0 else r["method"], r["chunk_size"], f2(r["recall@3"]),
         f2(r["recall@5"]), f2(r["mrr@10"]), f"{r['hits@5']} / {r['n']}"]
        for i, r in enumerate(test)], [36 * mm, 24 * mm, 24 * mm, 24 * mm, 24 * mm, CONTENT_W - 132 * mm],
        zebra=True))
    story.append(Spacer(1, 6))
    story.append(KeepTogether([fig(FIG / "recall5.png"),
                               P("Figure 1. Recall@5 on the test split. Black: 200-token chunks. Grey: "
                                 "450-token chunks.", "small")]))
    story.append(P("<b>Recall@5 by question style</b> (test split)", "h2"))
    story.append(table([[c.replace(" (", "\n(") for c in by_style[0].keys()]] + [list(r.values()) for r in by_style],
                       [36 * mm, 26 * mm, 36 * mm, 40 * mm, CONTENT_W - 138 * mm], zebra=True))
    best_dev = max(dev, key=lambda r: (float(r["recall@5"]), float(r["mrr@10"])))
    story.append(P("<b>What the numbers say</b>", "h2"))
    story += bullets([
        "Hybrid bge on 450-token chunks is best (0.83), followed by bge alone (0.74). Combining exact keyword "
        "matching with meaning-based matching catches both kinds of question.",
        "bge beats MiniLM at both sizes. Larger chunks help MiniLM even though it reads only the first 256 tokens "
        "of 98% of them: the first 256 tokens of a bigger chunk still carry more context.",
        "McNemar test, hybrid_bge_450 vs bm25_450: p = 0.25. The ranking is suggestive, not proven, at n = 23.",
        f"On the dev split the best setup was {best_dev['method']} with {best_dev['chunk_size']}-token chunks "
        f"(Recall@5 {float(best_dev['recall@5']):.2f}), which is the worst on test. With 7 dev questions one "
        "question moves the score by 14 points, so the generator's retriever was chosen on reasoning (strongest "
        "model, both signals combined) and not on the dev score alone.",
        "Questions that fail for every setup (Q20, Q30, Q31, and Q11 on dev) are kept for error analysis in Step 13.",
    ])

    # Step 8
    story += step_header(8, "Local LLMs with Ollama", "Feature 5 (Fully local), Phase 7")
    story.append(P("Ollama serves two open models on the laptop, both quantised to 4 bits per weight so a "
                   "7-billion-parameter model fits in about 4.7 GB of RAM. A smoke test gives each model one "
                   "passage and two questions, one answerable and one not, at temperature 0 so that answers are "
                   "repeatable."))
    story += code("src/llm_check.py", "ask")
    story.append(table([
        ["model", "size", "speed on CPU", "correct answer", "cited source", "refused unanswerable"],
        ["llama3.2:3b", "2.0 GB", "22 tokens/s", "yes", "<b>no</b>", "yes"],
        ["qwen2.5:7b", "4.7 GB", "11 tokens/s", "yes", "yes", "yes"],
    ], [26 * mm, 18 * mm, 26 * mm, 28 * mm, 26 * mm, CONTENT_W - 124 * mm], zebra=True))
    story.append(P("The smaller model is twice as fast but ignored the citation instruction: an early sign of the "
                   "speed and quality trade-off that Step 10 will measure on all questions."))

    # Step 9
    story += step_header(9, "Generation with citations and refusal", "Features 1 and 6, Phase 7")
    story.append(P("For each question: (1) hybrid retrieval returns the top 5 chunks; (2) a <b>gate</b> refuses "
                   "at once if even the best chunk's similarity is below a threshold; (3) the chunks are numbered "
                   "[S1] to [S5] with file and page; (4) the LLM answers under strict rules at temperature 0 with "
                   "an 8,192-token context window; (5) the [S#] tags are read back and mapped to file and page, "
                   "and tags that point to no source are flagged."))
    story += code("src/generate.py", start="SYSTEM_PROMPT = f", end='{REFUSAL}"""')
    story += code("src/generate.py", "answer")
    story.append(P("<b>Choosing the threshold on dev only.</b> The rule is: threshold = lowest similarity of any "
                   "answerable dev question minus 0.02, so the gate never blocks a real question. The test split "
                   "is never used, to avoid data leakage."))
    story += code("eval/tune_threshold.py", start="answerable = [s for", end="blocked = sum(")
    story.append(KeepTogether([fig(FIG / "threshold.png"),
                               P(f"Figure 2. Best bge similarity for the 10 dev questions. Black squares are "
                                 f"answerable, white squares are unanswerable. Threshold {settings['min_similarity']}"
                                 f" blocks none of them.", "small")]))
    story.append(P("<b>Result:</b> the unanswerable question Q05 (0.745) scored higher than the answerable Q03 "
                   "(0.615). Near-miss questions use the manuals' own vocabulary, so a similarity gate cannot catch "
                   "them; it only stops questions that are clearly off-topic. The refusal must come from the LLM, "
                   "which is why the system has two layers."))
    story.append(P("<b>Dev test of the full pipeline</b> (both LLMs, three dev questions)", "h2"))
    story.append(table([
        ["question", "type", "llama3.2:3b", "qwen2.5:7b"],
        ["Q33: minimum password length in Annex 11?", "near miss", "Refused correctly (37 s)",
         "Refused correctly (63 s)"],
        ["Q34: GMP training hours per year?", "near miss", "Refused correctly (27 s)", "Refused correctly (56 s)"],
        ["Q08: what must an electronic signature do?", "scenario",
         "Correct content; cited as \u201c(S3, 11.13)\u201d instead of [S3] (33 s)",
         "Correct content, cited [S3][S4] = WHO TRS 1033 p.16-17, 23 (66 s)"],
    ], [52 * mm, 20 * mm, 50 * mm, CONTENT_W - 122 * mm], zebra=True))
    story.append(P("The citation parser was extended to accept round brackets after this test, and qwen's correct "
                   "WHO source led to the Q08 label fix in Step 5. About 80% of the time per question is spent "
                   "reading the roughly 2,700 tokens of sources, not writing the answer.", "small"))
    story += code("src/generate.py", "extract_citations")

    # ===== DEVIATIONS, LIMITS, NEXT =====
    story += section("Changes from the proposal")
    story.append(table([
        ["proposal", "now", "reason"],
        ["5 to 8 documents, 300 to 500 pages", "13 documents, 332 pages",
         "More, shorter documents give questions across FDA, ICH, EU and WHO"],
        ["Chunks of about 300 and 800 tokens", "200 and 450 tokens",
         "Model input limits are 256 (MiniLM) and 512 (bge) tokens"],
        ["BM25 vs semantic", "Added hybrid (RRF) retrieval", "Cheap to add; it became the best setup"],
        ["Two top-k values", "Recall@3 and Recall@5; generator uses k = 5",
         "Measured as two cut-offs on the same ranking"],
        ["FAISS mentioned in background", "ChromaDB", "As listed in the proposal's features; persistent and local"],
    ], [52 * mm, 50 * mm, CONTENT_W - 102 * mm], zebra=True))

    story += section("Limitations so far")
    story += bullets([
        "<b>Small evaluation set.</b> 23 answerable test questions limit statistical power (p = 0.25 above).",
        "<b>One annotator.</b> Gold labels were checked against the source text, but a second annotator would "
        "allow an agreement score.",
        "<b>Page-level gold.</b> A hit means the right page, not necessarily the right sentence.",
        "<b>CPU speed.</b> 30 to 65 seconds per answer limits how many prompt variants can be tried.",
    ])

    story += section("Remaining work")
    story.append(table([
        ["step", "work", "output"],
        ["10", "Run all 40 questions through both LLMs on the chosen retriever", "results/answers_*.jsonl"],
        ["11", "Hand-score every answer: correctness, faithfulness, citation accuracy, correct refusal",
         "scoring sheet, score tables"],
        ["12", "RAGAS faithfulness and answer relevancy with a local Ollama judge", "RAGAS table, comparison with hand scores"],
        ["13", "Error analysis: retrieval misses, near-miss refusals, citation format", "error categories with examples"],
        ["14", "Gradio app: ask, read the answer, see the cited passages", "app.py, screenshots"],
        ["15 to 17", "README, final report, recorded demo, viva preparation", "final submission"],
    ], [18 * mm, 98 * mm, CONTENT_W - 116 * mm], zebra=True))

    story += section("Reproduce")
    story.append(Preformatted(
        "py -3.12 -m venv .venv ; .\\.venv\\Scripts\\Activate.ps1 ; pip install -r requirements.txt\n"
        "python -m src.ingest            # step 1  -> data/processed/pages.jsonl\n"
        "python -m src.clean             # step 2  -> pages_clean.jsonl\n"
        "python -m src.chunk             # step 3  -> chunks_200.jsonl, chunks_450.jsonl\n"
        "python -m eval.check_questions  # step 5  -> validates eval/questions.csv\n"
        "python -m src.embed_index       # step 6  -> chroma_db/ (4 collections)\n"
        "python -m eval.run_retrieval    # step 7  -> results/retrieval_*.csv, chart\n"
        "python -m src.llm_check         # step 8  (needs Ollama + both models)\n"
        "python -m eval.tune_threshold   # step 9  -> results/generation_settings.json\n"
        'python -m src.generate "Who must review production records before release?"',
        S["code"]))
    story.append(P("Environment: Windows 11, Python 3.12.3, PyTorch 2.15 (CPU), sentence-transformers 6.3, "
                   "ChromaDB 1.5.9, rank-bm25, PyMuPDF, Ollama 0.40.19. Code: " + escape(REPO), "small"))
    story.append(P("Development note: code was written with the help of an AI coding assistant (Claude Code). "
                   "All results in this report were produced by running the code in the repository.", "small"))

    doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=18 * mm, bottomMargin=17 * mm, title=f"Progress Report: {TITLE}",
                            author=STUDENT, subject=f"{COURSE}, {INSTRUCTOR}")
    doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)
    print(f"Saved {PDF}")


if __name__ == "__main__":
    build()
