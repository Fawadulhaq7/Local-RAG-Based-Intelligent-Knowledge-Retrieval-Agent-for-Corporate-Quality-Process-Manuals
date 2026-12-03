"""Step 3: split the cleaned pages into overlapping chunks.

Input:  data/processed/pages_clean.jsonl            (from src/clean.py)
Output: data/processed/chunks_200.jsonl             (small chunks)
        data/processed/chunks_450.jsonl             (large chunks)

One chunk per line:
    {"chunk_id": "FDA_OOS_2022.pdf::0012", "doc": "FDA_OOS_2022.pdf",
     "pages": [5, 6], "page": 5, "text": "...", "n_tokens": 196}

Why these sizes (the proposal said about 300 and 800):
  Both embedding models use the same WordPiece tokenizer, but they read at most
  256 tokens (all-MiniLM-L6-v2) and 512 tokens (bge-small-en-v1.5), including
  2 special tokens. An 800-token chunk would be cut off by both models while BM25
  reads all of it, which makes the comparison unfair. So:
    200 tokens  -> fits both models completely
    450 tokens  -> fits bge completely; MiniLM only reads its first 254 tokens
                   (this is reported as a finding, not hidden)

How it works:
  1. Each page is split into sentences. Every sentence remembers its page.
  2. Sentences are packed into a chunk until the next one would go over the size.
  3. The next chunk starts with the last sentences of the previous one (overlap),
     so a fact sitting on a boundary is complete in at least one chunk.
  4. Chunks may cross a page break; "pages" lists every page a chunk touches,
     and evaluation counts a hit if the correct page is in that list.

Run from the project folder:
    python -m src.chunk
"""

import json
import re
from collections import defaultdict
from pathlib import Path

from transformers import AutoTokenizer

IN_FILE = Path("data/processed/pages_clean.jsonl")
OUT_DIR = Path("data/processed")
TOKENIZER = "BAAI/bge-small-en-v1.5"       # same vocabulary as all-MiniLM-L6-v2

SIZES = {200: 30, 450: 70}                  # chunk size in tokens -> overlap in tokens (about 15%)

# Split after . ? ! ; followed by a space and a capital letter, digit, "(" or "§".
# "211.192" has no space after the dot, so section numbers are not split.
SENTENCE_END = re.compile(r"(?<=[.?!;])\s+(?=[A-Z0-9(§])")

tokenizer = AutoTokenizer.from_pretrained(TOKENIZER)


def count_tokens(text: str) -> int:
    return len(tokenizer(text, add_special_tokens=False)["input_ids"])


def split_long(sentence: str, max_tokens: int) -> list[str]:
    """Cut a sentence that is longer than a whole chunk into word groups that fit."""
    pieces, current = [], []
    for word in sentence.split():
        if current and count_tokens(" ".join(current + [word])) > max_tokens:
            pieces.append(" ".join(current))
            current = []
        current.append(word)
    if current:
        pieces.append(" ".join(current))
    return pieces


def sentences_with_pages(pages: list[dict], max_tokens: int) -> list[dict]:
    """Turn a document's pages into a list of {text, page, n_tokens} sentences."""
    units = []
    for p in pages:
        text = re.sub(r"\s*\n\s*", " ", p["text"]).strip()     # PDF line breaks -> spaces
        for sent in SENTENCE_END.split(text):
            sent = sent.strip()
            if not sent:
                continue
            for piece in split_long(sent, max_tokens) if count_tokens(sent) > max_tokens else [sent]:
                units.append({"text": piece, "page": p["page"], "n_tokens": count_tokens(piece)})
    return units


def make_chunks(doc: str, pages: list[dict], size: int, overlap: int) -> list[dict]:
    units = sentences_with_pages(pages, size)
    chunks, start = [], 0
    while start < len(units):
        # 1. pack sentences until the chunk is full
        end, total = start, 0
        while end < len(units) and total + units[end]["n_tokens"] <= size:
            total += units[end]["n_tokens"]
            end += 1
        end = max(end, start + 1)                               # always take at least one sentence
        group = units[start:end]
        text = " ".join(u["text"] for u in group)
        page_list = sorted({u["page"] for u in group})
        chunks.append({
            "chunk_id": f"{doc}::{len(chunks):04d}",
            "doc": doc,
            "pages": page_list,
            "page": page_list[0],
            "text": text,
            "n_tokens": count_tokens(text),
        })
        if end >= len(units):
            break
        # 2. step back over the last sentences until we have at least `overlap` tokens,
        #    but never repeat more than half a chunk
        back, carried = end, 0
        while (back - 1 > start and carried < overlap
               and carried + units[back - 1]["n_tokens"] <= size // 2):
            carried += units[back - 1]["n_tokens"]
            back -= 1
        start = back
    return chunks


def main() -> None:
    pages = [json.loads(l) for l in IN_FILE.open(encoding="utf-8")]
    by_doc = defaultdict(list)
    for p in pages:
        if p["n_words"] > 0:
            by_doc[p["doc"]].append(p)

    for size, overlap in SIZES.items():
        all_chunks = []
        for doc, doc_pages in by_doc.items():
            all_chunks.extend(make_chunks(doc, doc_pages, size, overlap))

        out_file = OUT_DIR / f"chunks_{size}.jsonl"
        with out_file.open("w", encoding="utf-8") as f:
            for c in all_chunks:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")

        tokens = [c["n_tokens"] for c in all_chunks]
        multi_page = sum(1 for c in all_chunks if len(c["pages"]) > 1)
        over_minilm = sum(1 for t in tokens if t > 254)
        print(f"size {size} (overlap {overlap}): {len(all_chunks)} chunks, "
              f"tokens avg {sum(tokens) / len(tokens):.0f}, max {max(tokens)}, "
              f"cross a page break {multi_page}, longer than MiniLM reads {over_minilm}")
        print(f"  saved {out_file}")


if __name__ == "__main__":
    main()
