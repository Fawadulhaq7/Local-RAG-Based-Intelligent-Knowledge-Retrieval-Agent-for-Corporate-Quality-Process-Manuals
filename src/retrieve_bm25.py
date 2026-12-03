"""Step 4: keyword search with BM25 (the baseline retriever).

Input:  data/processed/chunks_200.jsonl or chunks_450.jsonl   (from src/chunk.py)

Use it from the terminal:
    python -m src.retrieve_bm25 "What must an OOS investigation include?"
    python -m src.retrieve_bm25 "What must an OOS investigation include?" --size 450 --k 3

Use it from other code (Step 7 will do this):
    from src.retrieve_bm25 import BM25Retriever
    retriever = BM25Retriever(size=200)
    results = retriever.search("question", k=5)

BM25 is not machine learning. It scores each chunk with a formula based on:
  - how often the question's words appear in the chunk (with diminishing returns, k1)
  - how rare each word is across all chunks (IDF: rare words count much more)
  - the chunk's length compared with the average (b: long chunks get no free advantage)
"""

import argparse
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

CHUNK_DIR = Path("data/processed")

# Words, numbers, and section numbers kept whole: "211.192", "q10", "capa"
TOKEN = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*")


# Common words that carry no topic. Without this list, question words like "what",
# "does" and "must" get as much weight as real terms, and BM25 ranks chunks that
# happen to contain many questions (e.g. a table of contents) at the top.
STOPWORDS = set("""
a about above after again all also am an and any are as at be because been before being
below between both but by can could did do does doing down during each few for from further
had has have having he her here hers him his how i if in into is it its itself just me more
most my no nor not now of off on once only or other our ours out over own same she should so
some such than that the their theirs them then there these they this those through to too
under until up very was we were what when where which while who whom why will with would you
your yours
""".split())
# "must", "shall" and "may" are kept on purpose: in regulations they carry meaning.


def tokenize(text: str) -> list[str]:
    """Lowercase, split into words, drop stopwords. rank-bm25 does no text processing itself."""
    return [t for t in TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25Retriever:
    def __init__(self, size: int = 200, k1: float = 1.5, b: float = 0.75):
        path = CHUNK_DIR / f"chunks_{size}.jsonl"
        self.chunks = [json.loads(line) for line in path.open(encoding="utf-8")]
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in self.chunks], k1=k1, b=b)

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Return the k best chunks, best first, with rank and score."""
        scores = self.bm25.get_scores(tokenize(query))
        best = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [
            {"rank": r, "score": float(scores[i]), **self.chunks[i]}
            for r, i in enumerate(best, start=1)
        ]


def main() -> None:
    parser = argparse.ArgumentParser(description="BM25 keyword search over the GMP chunks")
    parser.add_argument("query", help="the question, in quotes")
    parser.add_argument("--size", type=int, default=200, choices=[200, 450], help="chunk size")
    parser.add_argument("--k", type=int, default=5, help="how many results")
    args = parser.parse_args()

    retriever = BM25Retriever(size=args.size)
    print(f"Searching {len(retriever.chunks)} chunks (size {args.size}) for: {args.query}\n")
    for r in retriever.search(args.query, k=args.k):
        pages = ", ".join(str(p) for p in r["pages"])
        print(f"#{r['rank']}  score {r['score']:.2f}  {r['doc']}  page {pages}")
        print(f"    {r['text'][:200]}...\n")


if __name__ == "__main__":
    main()
