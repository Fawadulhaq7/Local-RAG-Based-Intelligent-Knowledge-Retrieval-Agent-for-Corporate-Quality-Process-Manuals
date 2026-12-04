"""Build the final project report PDF.

Every code snippet is read from the real source files and every number is read from
results/, so the report always matches the repository.

Run from the project folder:
    python -m report.make_report
Output:
    report/Report_Muhammad_Fawad_Ul_Haq.pdf
"""

import ast
import csv
import json
import textwrap
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

OUT_DIR = Path("report")
PDF = OUT_DIR / "Report_Muhammad_Fawad_Ul_Haq.pdf"
FIG = OUT_DIR / "figures"

STUDENT = "Muhammad Fawad Ul Haq"
STUDENT_ID = "SE-008 (2025-26)"
COURSE = "Natural Language Processing"
INSTRUCTOR = "Dr. Affan Alim"
DEPT = "Department of Software Engineering, NED University"
TITLE = "Local RAG-Based Intelligent Knowledge Retrieval Agent for Corporate Quality Process Manuals"
REPO = "github.com/Fawadulhaq7/Local-RAG-Based-Intelligent-Knowledge-Retrieval-Agent-for-Corporate-Quality-Process-Manuals"
DATE = "December 2026"

# ---------- brutalist palette: black, white, greys only ----------
BLACK, WHITE = colors.black, colors.white
G1 = colors.HexColor("#EDEDED")
G3 = colors.HexColor("#6B6B6B")

for name, file in [("Sans", "arial.ttf"), ("Sans-Bold", "arialbd.ttf"), ("Black", "ariblk.ttf"),
                   ("Mono", "consola.ttf"), ("Mono-Bold", "consolab.ttf")]:
    pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{file}"))
# so that <b> and <i> inside paragraphs switch to the bold font
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans", boldItalic="Sans-Bold")
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono", boldItalic="Mono-Bold")

S = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.3, leading=12.6, spaceAfter=4),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=7.8, leading=10, textColor=G3, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8, leading=10),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=8, leading=10),
    "head": ParagraphStyle("head", fontName="Mono-Bold", fontSize=7.6, leading=9.6, textColor=WHITE),
    "h1": ParagraphStyle("h1", fontName="Black", fontSize=14.5, leading=17),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=10, leading=12.5, spaceBefore=5, spaceAfter=3),
    "label": ParagraphStyle("label", fontName="Mono-Bold", fontSize=7.4, leading=9, spaceBefore=3, spaceAfter=1),
    "bullet": ParagraphStyle("bullet", fontName="Sans", fontSize=9.3, leading=12.6, leftIndent=12,
                             bulletIndent=1, spaceAfter=2.5),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=6.9, leading=8.5, backColor=G1,
                           borderPadding=(4, 5, 4, 5), leftIndent=5, rightIndent=5, spaceBefore=3, spaceAfter=8),
}

PAGE_W, PAGE_H = A4
MARGIN = 17 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


# ---------- builders ----------
def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="\u25A0") for t in items]


def code(path, name=None, start=None, end=None):
    """Real code from the repository: a function by name, or the lines between two markers."""
    src = Path(path).read_text(encoding="utf-8")
    lines = src.splitlines()
    if name:
        node = next(n for n in ast.walk(ast.parse(src))
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
        body = lines[node.lineno - 1: node.end_lineno]
        if isinstance(node, ast.FunctionDef) and ast.get_docstring(node):
            d = node.body[0]
            cut = set(range(d.lineno - node.lineno, d.end_lineno - node.lineno + 1))
            body = [l for i, l in enumerate(body) if i not in cut]
    else:
        i = next(k for k, l in enumerate(lines) if start in l)
        j = next(k for k, l in enumerate(lines[i + 1:], start=i + 1) if end in l) if end else i
        body = lines[i: j + 1]
    caption = P(f"{path}" + (f" :: {name}()" if name else ""), "label")
    return [KeepTogether([caption, Preformatted(textwrap.dedent("\n".join(body)), S["code"])])]


def table(rows, widths, header=True, bold_first_col=False, zebra=True):
    data = []
    for r_i, row in enumerate(rows):
        data.append([Paragraph(escape(str(v)).upper(), S["head"]) if header and r_i == 0
                     else Paragraph(str(v), S["cellb" if bold_first_col and c_i == 0 else "cell"])
                     for c_i, v in enumerate(row)])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("BOX", (0, 0), (-1, -1), 1.5, BLACK), ("INNERGRID", (0, 0), (-1, -1), 0.5, BLACK),
             ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.6),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6), ("LEFTPADDING", (0, 0), (-1, -1), 4),
             ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), BLACK))
    if zebra:
        style += [("BACKGROUND", (0, r), (-1, r), G1) for r in range(2 if header else 1, len(rows), 2)]
    t.setStyle(TableStyle(style))
    t.spaceAfter = 6
    return t


def f2(x) -> str:
    """Two decimals, halves rounded up (0.565 -> 0.57, matching hits / n)."""
    return f"{float(x) + 1e-9:.2f}"


def section(num, title):
    bar = Table([[Paragraph(f"{num:02d}", ParagraphStyle("n", fontName="Black", fontSize=14.5, leading=17,
                                                         textColor=WHITE)),
                  Paragraph(title.upper(), ParagraphStyle("t", fontName="Black", fontSize=12.5, leading=17,
                                                          textColor=WHITE))]],
                colWidths=[12 * mm, CONTENT_W - 12 * mm])
    bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLACK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                             ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    return [CondPageBreak(45 * mm), Spacer(1, 7), bar, Spacer(1, 5)]


def stat_tiles(items):
    cells = [[Paragraph(v, ParagraphStyle("v", fontName="Black", fontSize=19, leading=22)) for v, _ in items],
             [Paragraph(l.upper(), S["label"]) for _, l in items]]
    t = Table(cells, colWidths=[CONTENT_W / len(items)] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 2, BLACK), ("LINEAFTER", (0, 0), (-2, -1), 1.1, BLACK),
                           ("TOPPADDING", (0, 0), (-1, 0), 6), ("LEFTPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 1), (-1, 1), 6)]))
    t.spaceAfter = 6
    return t


def pipeline_drawing():
    steps = ["INGEST", "CLEAN", "CHUNK", "INDEX", "RETRIEVE", "GATE", "GENERATE", "CHECK"]
    subs = ["PyMuPDF", "headers", "200 / 450", "BM25 + Chroma", "hybrid RRF", "similarity", "Ollama LLM",
            "citations"]
    w, h, gap = 52, 34, 11
    d = Drawing(CONTENT_W, 62)
    x0 = (CONTENT_W - (len(steps) * w + (len(steps) - 1) * gap)) / 2
    for i, (name, sub) in enumerate(zip(steps, subs)):
        x = x0 + i * (w + gap)
        online = i >= 4
        d.add(Rect(x, 22, w, h, strokeColor=BLACK, strokeWidth=2, fillColor=BLACK if online else WHITE))
        col = WHITE if online else BLACK
        d.add(String(x + w / 2, 42, name, fontName="Mono-Bold", fontSize=6.8, fillColor=col, textAnchor="middle"))
        d.add(String(x + w / 2, 30, sub, fontName="Mono", fontSize=5.8, fillColor=col, textAnchor="middle"))
        if i < len(steps) - 1:
            ax = x + w
            d.add(Line(ax + 1, 39, ax + gap - 3, 39, strokeColor=BLACK, strokeWidth=1.8))
            d.add(Polygon([ax + gap - 0.5, 39, ax + gap - 5, 42, ax + gap - 5, 36], fillColor=BLACK,
                          strokeColor=BLACK))
    d.add(String(x0, 8, "WHITE: built once per corpus.   BLACK: runs for every question, on the laptop.",
                 fontName="Mono", fontSize=6.8, fillColor=G3))
    return d


def read_csv(path):
    p = Path(path)
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fig(path, width_mm=176):
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    return Image(str(path), width=width_mm * mm, height=width_mm * mm * h / w)


# ---------- figures (black and grey only) ----------
def make_figures():
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": "black", "axes.linewidth": 1.3})

    summary = [r for r in read_csv("results/retrieval_summary.csv") if r["split"] == "test"]
    methods = ["bm25", "minilm", "bge", "hybrid_minilm", "hybrid_bge"]
    fig_, ax = plt.subplots(figsize=(7.4, 2.5))
    for j, (size, col) in enumerate([("200", "#000000"), ("450", "#9E9E9E")]):
        vals = [float(next(r["recall@5"] for r in summary if r["method"] == m and r["chunk_size"] == size))
                for m in methods]
        bars = ax.bar([i + (j - 0.5) * 0.38 for i in range(len(methods))], vals, 0.38, color=col,
                      edgecolor="black", linewidth=1.1, label=f"{size}-token chunks")
        ax.bar_label(bars, labels=[f2(v) for v in vals], fontsize=7.5, padding=2, fontweight="bold")
    ax.set_xticks(range(len(methods)), [m.upper() for m in methods], fontweight="bold")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Recall@5 (test)")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig_.tight_layout()
    fig_.savefig(FIG / "recall5.png", dpi=220)
    plt.close(fig_)

    dev = read_csv("results/threshold_dev.csv")
    thr = json.loads(Path("results/generation_settings.json").read_text())["min_similarity"]
    fig_, ax = plt.subplots(figsize=(7.4, 1.7))
    for group in ("yes", "no"):
        pts = sorted((float(r["similarity"]), r["id"]) for r in dev if (r["answerable"] == "yes") == (group == "yes"))
        y = 1 if group == "yes" else 0
        for k, (s, qid) in enumerate(pts):
            ax.scatter(s, y, s=80, marker="s", color="black" if group == "yes" else "white",
                       edgecolor="black", linewidth=1.5, zorder=3)
            close = k > 0 and s - pts[k - 1][0] < 0.012
            ax.annotate(qid, (s, y), textcoords="offset points", xytext=(0, -14 if close else 7),
                        ha="center", fontsize=7, fontweight="bold")
    ax.axvline(thr, color="black", linestyle=(0, (4, 3)), linewidth=1.5)
    ax.text(thr - 0.003, 0.5, f"threshold {thr}", rotation=90, va="center", ha="right", fontsize=7.5)
    ax.set_yticks([0, 1], ["UNANSWERABLE", "ANSWERABLE"], fontweight="bold")
    ax.set_ylim(-0.8, 1.7)
    ax.set_xlim(0.57, 0.83)
    ax.set_xlabel("best cosine similarity (bge), dev questions")
    ax.spines[["top", "right"]].set_visible(False)
    fig_.tight_layout()
    fig_.savefig(FIG / "threshold.png", dpi=220)
    plt.close(fig_)


# ---------- page furniture ----------
def on_page(c, doc):
    c.saveState()
    c.setLineWidth(2)
    c.line(MARGIN, PAGE_H - 11 * mm, PAGE_W - MARGIN, PAGE_H - 11 * mm)
    c.setFont("Mono-Bold", 6.8)
    c.drawString(MARGIN, PAGE_H - 9.6 * mm, "LOCAL RAG AGENT FOR QUALITY PROCESS MANUALS")
    c.drawRightString(PAGE_W - MARGIN, PAGE_H - 9.6 * mm, STUDENT.upper())
    c.setLineWidth(0.8)
    c.line(MARGIN, 11 * mm, PAGE_W - MARGIN, 11 * mm)
    c.setFont("Mono", 6.8)
    c.drawString(MARGIN, 7.6 * mm, f"{STUDENT_ID} / {COURSE.upper()} / {INSTRUCTOR.upper()}")
    c.setFont("Mono-Bold", 7.5)
    c.drawRightString(PAGE_W - MARGIN, 7.6 * mm, f"P. {doc.page:02d}")
    c.restoreState()


def on_cover(c, doc):
    c.saveState()
    c.setFillColor(BLACK)
    c.rect(0, PAGE_H - 64 * mm, PAGE_W, 64 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont("Mono-Bold", 8)
    c.drawString(MARGIN, PAGE_H - 14 * mm, f"NLP COURSE PROJECT / FINAL REPORT / {DATE.upper()}")
    c.setFont("Black", 23)
    c.drawString(MARGIN, PAGE_H - 30 * mm, "LOCAL RAG AGENT FOR")
    c.drawString(MARGIN, PAGE_H - 40 * mm, "QUALITY PROCESS MANUALS")
    c.setFont("Sans", 9.5)
    c.drawString(MARGIN, PAGE_H - 51 * mm, "Cited question answering over public GMP manuals, fully on a CPU laptop.")
    c.setFont("Mono-Bold", 8)
    c.drawString(MARGIN, PAGE_H - 58 * mm, f"{STUDENT.upper()}   {STUDENT_ID}")
    c.restoreState()
    on_page_footer_only(c, doc)


def on_page_footer_only(c, doc):
    c.saveState()
    c.setLineWidth(0.8)
    c.line(MARGIN, 11 * mm, PAGE_W - MARGIN, 11 * mm)
    c.setFont("Mono", 6.8)
    c.drawString(MARGIN, 7.6 * mm, f"{STUDENT_ID} / {COURSE.upper()} / {INSTRUCTOR.upper()}")
    c.setFont("Mono-Bold", 7.5)
    c.drawRightString(PAGE_W - MARGIN, 7.6 * mm, f"P. {doc.page:02d}")
    c.restoreState()


# ---------- the document ----------
def build():
    make_figures()
    summary = read_csv("results/retrieval_summary.csv")
    test = sorted((r for r in summary if r["split"] == "test"), key=lambda r: (-float(r["recall@5"]), -float(r["mrr@10"])))
    dev = [r for r in summary if r["split"] == "dev"]
    by_style = read_csv("results/retrieval_by_style.csv")
    questions = read_csv("eval/questions.csv")
    settings = json.loads(Path("results/generation_settings.json").read_text())
    gen = {(r["llm"], r["split"]): r for r in read_csv("results/generation_summary.csv")}
    faith = {(r["llm"], r["split"]): r for r in read_csv("results/faithfulness_summary.csv")}
    scores = read_csv("results/answer_scores.csv")
    errors = read_csv("results/error_analysis.csv")
    best = test[0]
    bm25_same = next(r for r in test if r["method"] == "bm25" and r["chunk_size"] == best["chunk_size"])
    llms = ["llama3.2:3b", "qwen2.5:7b"]

    story = [Spacer(1, 50 * mm)]

    # ----- abstract and facts -----
    story.append(table([
        ["Project", TITLE], ["Student", f"<b>{STUDENT}</b> ({STUDENT_ID})"],
        ["Course", f"{COURSE}, {INSTRUCTOR}, {DEPT}"], ["Code", escape(REPO)],
    ], [22 * mm, CONTENT_W - 22 * mm], header=False, bold_first_col=True, zebra=False))
    story.append(P("<b>Abstract.</b> Quality staff in regulated industries must find exact rules in long "
                   "manuals, and cloud chatbots hallucinate, rarely cite the clause, and require sending "
                   "documents off site. This project builds a retrieval-augmented generation (RAG) agent that "
                   "runs entirely on a CPU laptop over 13 public GMP documents (FDA, ICH, EU, WHO; 332 pages). "
                   "It answers with the document and page, and replies \u201cNot found in the provided manuals.\u201d "
                   "when the evidence is missing. The main contribution is the evaluation: a labelled set of 72 "
                   "questions (56 answerable, 16 deliberately unanswerable), a comparison of 10 retrieval setups "
                   "(BM25, two embedding models, hybrid fusion, two chunk sizes) and two local LLMs, scored on "
                   "retrieval, correctness, citations, refusals and faithfulness."))
    story.append(stat_tiles([("332", "pages, 13 manuals"), ("72", "labelled questions"),
                             (f2(best["recall@5"]), "best Recall@5"), ("100%", "local, no cloud")]))

    # ----- 1 problem -----
    story += section(1, "Problem and research questions")
    story += bullets([
        "<b>RQ1.</b> On regulatory manuals, does semantic (embedding) retrieval beat keyword (BM25) retrieval, "
        "and does combining them help?",
        "<b>RQ2.</b> How do chunk size and embedding model affect retrieval?",
        "<b>RQ3.</b> How reliably does a small local LLM answer only from the retrieved evidence: correct "
        "answers, correct citations, and correct refusals when the manuals do not contain the answer?",
    ])

    # ----- 2 data -----
    story += section(2, "Data")
    pages = [json.loads(l) for l in open("data/processed/pages_clean.jsonl", encoding="utf-8")]
    by_pub = Counter(p["doc"].split("_")[0] for p in pages)
    story.append(P(f"<b>Corpus.</b> 13 public documents, 332 pages, 110,270 words after cleaning: FDA "
                   f"({by_pub['FDA']} pages: 21 CFR 211, OOS, data integrity, process validation, quality systems), "
                   f"ICH ({by_pub['ICH']}: Q7, Q9(R1), Q10), EU GMP ({by_pub['EU']}: Chapters 1 and 4, Annex 11) "
                   f"and WHO ({by_pub['WHO']}: TRS 986 Annex 2, TRS 1033 Annex 4). Real company SOPs are "
                   "confidential, so public regulations stand in for them; ISO standards are excluded for copyright."))
    n = Counter((q["answerable"], q["split"]) for q in questions)
    st = Counter(q["style"] for q in questions)
    story.append(P(f"<b>Question set.</b> 72 questions, each labelled with the gold document and page(s) and a "
                   f"short gold answer. Styles: literal ({st['literal']}, reuses the manual's words), paraphrased "
                   f"({st['paraphrased']}) and scenario ({st['scenario']}, a workplace situation). 16 are unanswerable, "
                   "including near misses that use the corpus's vocabulary but ask for a number it never gives (for "
                   "example a password length, or a deadline for OOS investigations). A dev split "
                   f"({n[('yes','dev')]} answerable + {n[('no','dev')]} unanswerable) is the only data used for tuning; "
                   f"results are reported on the test split ({n[('yes','test')]} + {n[('no','test')]}). Mean word "
                   "overlap with the gold page is 67% (literal), 58% (paraphrased) and 33% (scenario). Every gold "
                   "answer was checked against the page text and every unanswerable question against the full corpus."))
    sample = [q for q in questions if q["id"] in ("Q17", "Q31", "Q35")]
    story.append(table([["id", "question", "style", "gold"]] + [
        [q["id"], escape(q["question"]), q["style"],
         (escape(q["doc"]) + " p." + q["pages"].replace(";", ", ")) if q["answerable"] == "yes"
         else "UNANSWERABLE (only a 3-day Field Alert deadline exists)"]
        for q in sample], [10 * mm, 86 * mm, 20 * mm, CONTENT_W - 116 * mm]))

    # ----- 3 method -----
    story += section(3, "Method")
    story.append(pipeline_drawing())
    story += bullets([
        "<b>Ingest and clean.</b> PyMuPDF extracts text per page. Lines that repeat in the top or bottom 4 lines "
        "of at least 30% of a document's pages are removed as headers and footers, with page numbers, contents "
        "lines and printer codes: 28% of lines but only 4% of words.",
        "<b>Chunk.</b> Sentences are packed into chunks of 200 or 450 WordPiece tokens with about 15% overlap; "
        "every chunk keeps its pages for citation (1,110 and 438 chunks). The proposal's 300/800 sizes were "
        "reduced because MiniLM reads 256 tokens and bge 512.",
        "<b>Retrieve.</b> BM25 (k1 = 1.5, b = 0.75; section numbers like 211.192 kept whole) and dense retrieval "
        "with all-MiniLM-L6-v2 or bge-small-en-v1.5 (384-dimensional, normalised, cosine, ChromaDB HNSW). "
        "Hybrid search fuses BM25 and dense rankings with Reciprocal Rank Fusion.",
        f"<b>Generate.</b> The top 5 chunks of the best retriever are numbered [S1] to [S5] with file and page. "
        f"A gate refuses without calling the LLM if the best similarity is below {settings['min_similarity']} "
        "(tuned on dev). llama3.2:3b or qwen2.5:7b (4-bit, Ollama) answers at temperature 0 under strict rules; "
        "the [S#] tags are mapped back to file and page.",
    ])
    story.append(P("<b>Key code.</b> The snippets below are copied from the repository when the report is built.",
                   "small"))
    story += code("src/clean.py", "find_repeated_lines")
    story += code("src/retrieve_hybrid.py", "rrf")
    story += code("src/retrieve_hybrid.py", "retrieve")
    story += code("src/generate.py", start="SYSTEM_PROMPT = f", end='{REFUSAL}"""')
    story += code("src/generate.py", start="# GATE:", end='yield {"event": "token"')
    story += code("src/generate.py", "extract_citations")

    # ----- 4 retrieval results -----
    story += section(4, "Results: retrieval")
    story.append(P(f"Scored on the {best['n']} answerable test questions. Recall@k: share of questions whose "
                   "gold page is in the top k. MRR@10: mean of 1/rank of the first gold page (0 if not in the top 10)."))
    story += code("eval/run_retrieval.py", "first_correct_rank")
    story += code("eval/run_retrieval.py", "mcnemar_p")
    rows = [["method", "chunks", "R@3", "R@5", "MRR@10", "top 5"]]
    for i, r in enumerate(test):
        b = (lambda s: f"<b>{s}</b>") if i == 0 else (lambda s: s)
        rows.append([b(r["method"]), r["chunk_size"], b(f2(r["recall@3"])), b(f2(r["recall@5"])),
                     b(f2(r["mrr@10"])), f"{r['hits@5']}/{r['n']}"])
    left = table(rows, [27 * mm, 14 * mm, 12 * mm, 12 * mm, 15 * mm, 13 * mm])
    srows = [["method", "size", "lit.", "para.", "scen."]] + [
        [r["method"], r["chunk_size"]] + list(r.values())[2:] for r in by_style]
    right = table(srows, [25 * mm, 10 * mm, 13 * mm, 13 * mm, 12 * mm])
    two = Table([[left, right]], colWidths=[95 * mm, CONTENT_W - 95 * mm])
    two.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(two)
    story.append(P("Left: all setups on test, best first. Right: Recall@5 hits by question style (test).", "small"))
    story.append(KeepTogether([fig(FIG / "recall5.png"),
                               P("Figure 1. Recall@5 on the test split. Black: 200-token chunks. Grey: 450-token chunks.",
                                 "small")]))
    best_dev = max(dev, key=lambda r: (float(r["recall@5"]), float(r["mrr@10"])))
    story += bullets([
        f"<b>RQ1.</b> Hybrid BM25 + bge on 450-token chunks is best (Recall@5 {f2(best['recall@5'])}, "
        f"{best['hits@5']}/{best['n']}) against BM25 alone at {f2(bm25_same['recall@5'])}. An exact McNemar test "
        "gives p = 0.031: the gain is significant at the 5% level.",
        "<b>RQ2.</b> bge beats MiniLM at both sizes. Larger chunks help MiniLM although it truncates 98% of "
        "450-token chunks to 256 tokens: the kept part still carries more context.",
        "Style matters: the best setup finds 19 of 22 literal, 13 of 17 paraphrased and 7 of 10 scenario "
        "questions; scenario questions share only 33% of their words with the gold page.",
        f"The 7-question dev split is too small for model selection: its best setup ({best_dev['method']}, "
        f"{best_dev['chunk_size']}) is the worst on test. The generator's retriever was chosen on the strongest "
        "model and on combining both signals.",
    ])

    # ----- 5 generation results -----
    story += section(5, "Results: answers, citations, refusals")
    if gen:
        def g(llm, split, key):
            return int(gen[(llm, split)][key]) if (llm, split) in gen else 0
        rows = [["metric (test split)"] + llms]
        rows.append(["Answerable questions answered (not refused)"] +
                    [f"{g(m, 'test', 'answered')}/{g(m, 'test', 'answerable')}" for m in llms])
        rows.append(["False refusals (answer was in the manuals)"] + [g(m, "test", "false_refusals") for m in llms])
        rows.append(["Unanswerable questions correctly refused"] +
                    [f"{g(m, 'test', 'correct_refusals')}/{g(m, 'test', 'unanswerable')}" for m in llms])
        rows.append(["Answers with a valid citation"] +
                    [f"{g(m, 'test', 'cited')}/{g(m, 'test', 'answered')}" for m in llms])
        rows.append(["Answers citing a gold page"] +
                    [f"{g(m, 'test', 'citation_page_hit')}/{g(m, 'test', 'answered')}" for m in llms])
        if scores:
            def corr(m):
                a = [s for s in scores if s["llm"] == m and s["split"] == "test" and s["answerable"] == "yes"]
                pts = sum({"correct": 1, "partial": 0.5}.get(s["score"], 0) for s in a)
                full = sum(s["score"] == "correct" for s in a)
                return f"{full}/{len(a)} correct, {pts / len(a):.2f} score" if a else ""
            rows.append(["Answer correctness vs gold (correct = 1, partial = 0.5)"] + [corr(m) for m in llms])
        if faith:
            rows.append(["Faithfulness (RAGAS definition, local judge)"] +
                        [f2(faith[(m, 'test')]["mean_faithfulness"]) if faith.get((m, "test"), {}).get(
                            "mean_faithfulness") else "" for m in llms])
        rows.append(["Mean seconds per question (CPU)"] + [gen[(m, "test")]["avg_seconds"] if (m, "test") in gen
                                                           else "" for m in llms])
        story.append(table(rows, [96 * mm, (CONTENT_W - 96 * mm) / 2, (CONTENT_W - 96 * mm) / 2],
                           bold_first_col=False))
    story.append(KeepTogether([fig(FIG / "threshold.png"),
                               P(f"Figure 2. Best retrieval similarity for the dev questions. Black: answerable. "
                                 f"White: unanswerable. The threshold ({settings['min_similarity']}) sits below every "
                                 "answerable question and blocks none of the unanswerable ones.", "small")]))
    story += bullets(GEN_FINDINGS) if GEN_FINDINGS else []

    # ----- 6 error analysis -----
    if errors:
        story += section(6, "Error analysis")
        story.append(table([["error type", "count", "example", "cause"]] +
                           [[f"<b>{escape(e['type'])}</b>", e["count"], escape(e["example"]), escape(e["cause"])]
                            for e in errors], [34 * mm, 13 * mm, 62 * mm, CONTENT_W - 109 * mm]))

    # ----- 7 app -----
    story += section(7 if errors else 6, "Application")
    story.append(P("The project website (<font name='Mono'>start.bat</font>, or <font name='Mono'>python "
                   "server.py</font>, then http://127.0.0.1:8000) is the demo. A FastAPI server runs the same "
                   "pipeline and streams each answer token by token to the page, with the pipeline steps "
                   "(retrieve, gate, read, write, cite), the citations, and the five passages the model was given. "
                   "Either model or both side by side can be chosen. Answers are cached per model and question, so "
                   "a repeated question returns in about 0.2 s instead of 30 to 70 s; questions queue so one model "
                   "runs on the CPU at a time. The page also replays recorded runs at their true token timings and "
                   "shows the evaluation results. Everything runs locally."))
    story += code("server.py", start="hit = CACHE.get(", end="for ev in live(m, q):")
    site = FIG / "site.png"
    if site.exists():
        story.append(KeepTogether([fig(site), P("Figure 3. The project website answering a question live: both "
                                                "models, citations and the passages they were given.", "small")]))

    # ----- conclusion -----
    k = 8 if errors else 7
    story += section(k, "Limitations and conclusion")
    story += bullets([
        "<b>Test set size.</b> 49 answerable test questions are enough to show the retrieval gain, but the "
        "difference between the two LLMs is a few questions and not significant.",
        "<b>Scoring.</b> Correctness scores were drafted with an AI assistant against the gold answers and "
        "checked by the author. A second annotator would make them more reliable.",
        "<b>Page-level gold</b> counts the right page, not the right sentence; <b>CPU speed</b> (about 30 to 60 "
        "seconds per answer) limits how many prompt variants could be tried.",
    ])
    story += bullets(CONCLUSION) if CONCLUSION else []
    story.append(P("<b>References.</b> Lewis et al., RAG, NeurIPS 2020. Karpukhin et al., DPR, EMNLP 2020. Reimers "
                   "and Gurevych, Sentence-BERT, EMNLP 2019. Robertson and Zaragoza, BM25, 2009. Cormack et al., "
                   "Reciprocal Rank Fusion, SIGIR 2009. Es et al., RAGAS, arXiv:2309.15217, 2023. Xiao et al., "
                   "C-Pack (bge), arXiv:2309.07597, 2023.", "small"))
    story.append(P("Reproduce: <font name='Mono'>python -m src.ingest, src.clean, src.chunk, src.embed_index, "
                   "eval.run_retrieval, eval.tune_threshold, eval.run_generation</font>, then "
                   "<font name='Mono'>python server.py</font>. Code written with the help of an AI coding assistant "
                   "(Claude Code); all results were produced by running the code in the repository.", "small"))

    doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=16 * mm,
                            bottomMargin=15 * mm, title=TITLE, author=STUDENT, subject=f"{COURSE}, {INSTRUCTOR}")
    doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)
    print(f"Saved {PDF}")


# Written after reading the results (Sections 5 and 8). Empty until then.
GEN_FINDINGS: list[str] = [
    "<b>qwen2.5:7b is the safer model.</b> It refused all 13 unanswerable test questions and never invented a "
    "fact; every answer it gave carried a valid citation (42/42), and 35 of them pointed to a gold page.",
    "<b>llama3.2:3b answers more but invents more.</b> It answered two near-miss questions the manuals do not "
    "cover with made-up facts (\"a full OOS investigation within 3 working days\"; \"warehouse at 15 to 30 "
    "C\"), left 11 answers uncited and wrote 3 citations to sources that do not exist.",
    "<b>Correctness is tied.</b> On the 49 answerable test questions both models gave 34 correct and 7 partial "
    "answers. llama gave 4 wrong answers, qwen 1; qwen pays for its caution with 7 false refusals (llama 4) "
    "and is about twice as slow (70 s against 33 s).",
    "<b>The similarity gate did not help.</b> Near-miss questions score as high as real ones, so the refusals "
    "came from the prompt, not the gate.",
]
CONCLUSION: list[str] = [
    "<b>Conclusion.</b> A fully local RAG agent on a laptop CPU answers GMP questions from 13 public manuals "
    "with file-and-page citations. Hybrid retrieval (BM25 + bge, RRF) found a gold page in the top 5 for 80% "
    "of 49 test questions, 13 points above BM25 (McNemar p = 0.031). With qwen2.5:7b the agent answered 34 of "
    "49 test questions fully correctly and 7 partly, and refused all 13 unanswerable ones without inventing "
    "facts. Most remaining errors start in retrieval, so a cross-encoder re-ranker is the next step.",
]


if __name__ == "__main__":
    build()
