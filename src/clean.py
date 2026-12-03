"""Step 2: clean the page text extracted in Step 1.

Input:  data/processed/pages.jsonl        (from src/ingest.py)
Output: data/processed/pages_clean.jsonl  (same fields, cleaned "text")

What it removes or fixes, per document:
  1. Repeated headers and footers, e.g. "Contains Nonbinding Recommendations",
     "WHO Technical Report Series No. 986, 2014", printer codes in the CFR file.
  2. Lines that are only a page number, e.g. "17" or "ii".
  3. Table-of-contents lines with dot leaders, e.g. "Corrective Action ........ 22".
     They contain every topic's keywords and would confuse search.
  4. Words broken across lines, e.g. "docu-" + "mentation" -> "documentation".
  5. Extra spaces and tabs.

Run from the project folder:
    python -m src.clean
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

IN_FILE = Path("data/processed/pages.jsonl")
OUT_FILE = Path("data/processed/pages_clean.jsonl")

EDGE_LINES = 4          # how many lines at the top and bottom of a page count as header/footer zone
MIN_SHARE = 0.30        # a line repeated in the zone on at least 30% of a document's pages is a header/footer
MIN_PAGES = 4           # only look for repeats in documents with at least this many pages

PAGE_NUMBER = re.compile(r"^(\d{1,4}|[ivxlc]{1,6})$", re.IGNORECASE)   # "17", "ii", "xiv"
TOC_LINE = re.compile(r"\.{5,}\s*\d+\s*$")                             # "Title ........ 22"
# Printer codes in the CFR file that sit mid-page, e.g. "VerDate Sep<11>2014", "Jkt 265076"
PRINTER_CODE = re.compile(r"^(VerDate\b|Jkt \d|PO \d{5}|Frm \d|Fmt \d|Sfmt \d|E:\\|Y:\\SGML)|PROD with")


def normalize(line: str) -> str:
    """Make a line comparable across pages: trim, collapse spaces, replace digits with #."""
    line = re.sub(r"\s+", " ", line.strip())
    return re.sub(r"\d", "#", line).lower()


def find_repeated_lines(pages: list[dict]) -> set[str]:
    """Return normalized lines that appear in the header/footer zone of many pages."""
    if len(pages) < MIN_PAGES:
        return set()
    counts = Counter()
    for p in pages:
        lines = [l for l in p["text"].splitlines() if l.strip()]
        zone = lines[:EDGE_LINES] + lines[-EDGE_LINES:]
        counts.update(set(normalize(l) for l in zone))       # set(): count each line once per page
    limit = MIN_SHARE * len(pages)
    return {
        line for line, n in counts.items()
        if n >= limit and len(line) > 1
        and (re.search(r"[a-z]", line) or re.fullmatch(r"[#\s]+", line))   # skip section numbers like "4.2"
    }


def clean_page(text: str, repeated: set[str]) -> tuple[str, int]:
    """Clean one page. Returns the new text and how many lines were removed."""
    lines = [l for l in text.splitlines() if l.strip()]
    kept, removed = [], 0
    for i, line in enumerate(lines):
        in_zone = i < EDGE_LINES or i >= len(lines) - EDGE_LINES
        stripped = line.strip()
        if in_zone and normalize(line) in repeated:            # 1. header/footer
            removed += 1
            continue
        if PAGE_NUMBER.match(stripped):                        # 2. page number only
            removed += 1
            continue
        if TOC_LINE.search(stripped):                          # 3. table of contents
            removed += 1
            continue
        if PRINTER_CODE.search(stripped):                      # 3b. printer codes (CFR file)
            removed += 1
            continue
        kept.append(re.sub(r"[ \t]+", " ", stripped))         # 5. extra spaces and tabs

    joined = "\n".join(kept)
    joined = re.sub(r"([a-z])-\n([a-z])", r"\1\2", joined)    # 4. "docu-\nmentation" -> "documentation"
    return joined, removed


def main() -> None:
    pages = [json.loads(l) for l in IN_FILE.open(encoding="utf-8")]
    by_doc = defaultdict(list)
    for p in pages:
        by_doc[p["doc"]].append(p)

    out = []
    for doc, doc_pages in by_doc.items():
        repeated = find_repeated_lines(doc_pages)
        words_before = sum(p["n_words"] for p in doc_pages)
        lines_removed = 0
        for p in doc_pages:
            text, removed = clean_page(p["text"], repeated)
            lines_removed += removed
            out.append({**p, "text": text, "n_words": len(text.split())})
        words_after = sum(r["n_words"] for r in out if r["doc"] == doc)
        print(f"{doc:42} lines removed {lines_removed:4}   words {words_before:6} -> {words_after:6}")
        for line in sorted(repeated):
            print(f"      header/footer: {line[:70]}")

    with OUT_FILE.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Saved {len(out)} cleaned pages to {OUT_FILE}")


if __name__ == "__main__":
    main()
