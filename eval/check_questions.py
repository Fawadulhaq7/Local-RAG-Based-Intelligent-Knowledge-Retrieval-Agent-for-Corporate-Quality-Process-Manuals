"""Step 5 helper: check eval/questions.csv for mistakes and show progress.

Run from the project folder after every few questions you add:
    python -m eval.check_questions

It checks each row, then compares the totals with the targets:
    40 questions: 30 answerable, 10 unanswerable
    10 in the dev split (7 answerable, 3 unanswerable), 30 in the test split
    a mix of literal, paraphrased and scenario questions
    every document used at least once

It also measures "word overlap": the share of the question's words that appear on
the gold page. High overlap makes the question easy for keyword search (BM25).
Paraphrased and scenario questions should have clearly lower overlap than literal ones.
"""

import csv
import json
import re
from collections import Counter
from pathlib import Path

from src.retrieve_bm25 import tokenize

QUESTIONS = Path("eval/questions.csv")
PAGES = Path("data/processed/pages_clean.jsonl")

COLUMNS = ["id", "question", "answerable", "doc", "pages", "gold_answer",
           "style", "split", "alt_sources", "notes"]
STYLES = {"literal", "paraphrased", "scenario"}
TARGETS = {"total": 40, "answerable": 30, "unanswerable": 10, "dev": 10, "test": 30}


def parse_pages(text: str) -> list[int]:
    """'4' -> [4], '20;21' -> [20, 21]"""
    return [int(p) for p in re.split(r"[;,\s]+", text.strip()) if p]


def main() -> None:
    pages = [json.loads(l) for l in PAGES.open(encoding="utf-8")]
    page_text = {(p["doc"], p["page"]): p["text"] for p in pages}
    page_count = Counter(p["doc"] for p in pages)

    with QUESTIONS.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            print(f"Missing columns: {missing}")
            return
        rows = list(reader)

    problems, overlap = [], {s: [] for s in STYLES}
    seen_ids = set()
    for i, r in enumerate(rows, start=2):                     # row 1 is the header
        rid = r["id"].strip() or f"row {i}"
        def bad(msg): problems.append(f"{rid}: {msg}")

        if rid in seen_ids:
            bad("duplicate id")
        seen_ids.add(rid)
        if not r["question"].strip():
            bad("question is empty")
        if r["style"] not in STYLES:
            bad(f"style must be one of {sorted(STYLES)}")
        if r["split"] not in {"dev", "test"}:
            bad("split must be dev or test")

        if r["answerable"] == "yes":
            doc = r["doc"].strip()
            if doc not in page_count:
                bad(f"doc '{doc}' is not a file in data/raw")
                continue
            try:
                gold_pages = parse_pages(r["pages"])
            except ValueError:
                bad(f"pages '{r['pages']}' must be numbers like 4 or 20;21")
                continue
            if not gold_pages:
                bad("pages is empty")
            for p in gold_pages:
                if not 1 <= p <= page_count[doc]:
                    bad(f"page {p} does not exist ({doc} has {page_count[doc]} pages)")
            if not r["gold_answer"].strip():
                bad("gold_answer is empty")
            for alt in filter(None, r["alt_sources"].split(";")):
                alt_doc, _, alt_page = alt.strip().rpartition(":")
                if alt_doc not in page_count or not alt_page.isdigit():
                    bad(f"alt_sources entry '{alt}' must look like FILE.pdf:12")
            # word overlap between the question and the gold page(s)
            q_words = set(tokenize(r["question"]))
            page_words = set()
            for p in gold_pages:
                page_words |= set(tokenize(page_text.get((doc, p), "")))
            if q_words and r["style"] in STYLES:
                overlap[r["style"]].append(len(q_words & page_words) / len(q_words))
        elif r["answerable"] == "no":
            if r["doc"].strip() or r["pages"].strip():
                bad("unanswerable questions must leave doc and pages empty")
        else:
            bad("answerable must be yes or no")

    print(f"Checked {len(rows)} questions\n")
    print("Problems:" if problems else "Problems: none")
    for p in problems:
        print("  - " + p)

    answerable = [r for r in rows if r["answerable"] == "yes"]
    counts = {
        "total": len(rows),
        "answerable": len(answerable),
        "unanswerable": sum(r["answerable"] == "no" for r in rows),
        "dev": sum(r["split"] == "dev" for r in rows),
        "test": sum(r["split"] == "test" for r in rows),
    }
    print("\nProgress (have / target):")
    for k, target in TARGETS.items():
        print(f"  {k:13} {counts[k]:3} / {target}")
    dev_unans = sum(r["split"] == "dev" and r["answerable"] == "no" for r in rows)
    print(f"  dev unanswerable {dev_unans} / 3")

    print("\nStyles:", dict(Counter(r["style"] for r in rows)))
    print("\nWord overlap with the gold page (lower = harder for BM25):")
    for style in ["literal", "paraphrased", "scenario"]:
        vals = overlap[style]
        if vals:
            print(f"  {style:12} {sum(vals) / len(vals):.0%} average over {len(vals)} questions")

    used = Counter(r["doc"] for r in answerable)
    unused = sorted(set(page_count) - set(used))
    print("\nQuestions per document:")
    for doc in sorted(page_count):
        print(f"  {used.get(doc, 0):2}  {doc}")
    if unused:
        print(f"\nNot used yet: {len(unused)} documents")


if __name__ == "__main__":
    main()
