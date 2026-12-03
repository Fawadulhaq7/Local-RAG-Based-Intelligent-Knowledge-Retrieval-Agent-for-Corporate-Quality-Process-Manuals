"""Step 1: extract text from every PDF in data/raw, page by page.

Output: data/processed/pages.jsonl
One JSON object per line, one line per page:
    {"doc": "FDA_OOS_2022.pdf", "page": 3, "text": "...", "n_words": 412}

Run from the project folder:
    python -m src.ingest
"""

import json
from pathlib import Path

import pymupdf  # PyMuPDF. Use this name, not "fitz".

RAW_DIR = Path("data/raw")
OUT_FILE = Path("data/processed/pages.jsonl")


def extract_pages(pdf_path: Path) -> list[dict]:
    """Return one record per page of a single PDF."""
    records = []
    with pymupdf.open(pdf_path) as doc:                     # open the PDF, close it automatically
        for page_num, page in enumerate(doc, start=1):      # page numbers 1, 2, 3... like a PDF viewer
            text = page.get_text()                          # the page's text
            records.append({
                "doc": pdf_path.name,                       # file name, used for citations
                "page": page_num,                           # page number, used for citations
                "text": text,
                "n_words": len(text.split()),
            })
    return records


def main() -> None:
    pdf_files = sorted(RAW_DIR.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDFs in {RAW_DIR}")

    all_records = []
    for pdf_path in pdf_files:
        pages = extract_pages(pdf_path)
        print(f"  {pdf_path.name:42} {len(pages):3} pages")
        all_records.extend(pages)

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:        # one JSON object per line (JSONL)
        for record in all_records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Saved {len(all_records)} pages to {OUT_FILE}")


if __name__ == "__main__":
    main()
