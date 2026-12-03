"""Step 9a: hybrid search = BM25 + embeddings, merged with Reciprocal Rank Fusion (RRF).

This was the best retriever in Step 7 (hybrid_bge with 450-token chunks), so the
answer generator (src/generate.py) uses it.

Use it from the terminal:
    python -m src.retrieve_hybrid "What must an OOS investigation include?"

Use it from other code:
    from src.retrieve_hybrid import HybridRetriever
    retriever = HybridRetriever(model="bge", size=450)
    results, similarity = retriever.retrieve("question", k=5)

How RRF works: each chunk gets 1 / (60 + rank) from every list it appears in, and the
scores are added. A chunk ranked high by BOTH BM25 and embeddings wins. Only ranks are
used, never raw scores, because BM25 scores (0 to 30+) and cosine similarities (0 to 1)
are on different scales and cannot be added directly.
"""

import argparse
from collections import defaultdict

from src.retrieve_bm25 import BM25Retriever
from src.retrieve_dense import DenseRetriever

RRF_K = 60     # standard constant from the RRF paper (Cormack et al., 2009)
POOL = 50      # how many results each retriever gives to the fusion


def rrf(*ranked_lists: list[dict], k: int = RRF_K) -> list[dict]:
    """Reciprocal Rank Fusion: score(chunk) = sum over lists of 1 / (k + rank)."""
    scores, by_id = defaultdict(float), {}
    for results in ranked_lists:
        for r in results:
            scores[r["chunk_id"]] += 1.0 / (k + r["rank"])
            by_id[r["chunk_id"]] = r
    fused = sorted(scores, key=scores.get, reverse=True)
    return [{**by_id[cid], "rank": i, "score": scores[cid]} for i, cid in enumerate(fused, start=1)]


class HybridRetriever:
    def __init__(self, model: str = "bge", size: int = 450):
        self.bm25 = BM25Retriever(size=size)
        self.dense = DenseRetriever(model=model, size=size)

    def retrieve(self, query: str, k: int = 5) -> tuple[list[dict], float]:
        """Return (top k fused chunks, best cosine similarity from the embedding search).

        The similarity is the 'how relevant does anything look?' signal used to refuse
        questions the manuals cannot answer. RRF scores cannot be used for that, because
        they depend only on ranks: there is always a rank 1, even for a nonsense question.
        """
        dense = self.dense.search(query, k=POOL)
        sparse = self.bm25.search(query, k=POOL)
        return rrf(sparse, dense)[:k], dense[0]["score"]

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Same shape as the other retrievers' search()."""
        return self.retrieve(query, k)[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid (BM25 + embeddings) search")
    parser.add_argument("query", help="the question, in quotes")
    parser.add_argument("--model", default="bge", choices=["minilm", "bge"])
    parser.add_argument("--size", type=int, default=450, choices=[200, 450])
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    results, sim = HybridRetriever(args.model, args.size).retrieve(args.query, args.k)
    print(f"Best embedding similarity: {sim:.3f}\n")
    for r in results:
        pages = ", ".join(str(p) for p in r["pages"])
        print(f"#{r['rank']}  rrf {r['score']:.4f}  {r['doc']}  page {pages}")
        print(f"    {r['text'][:200]}...\n")


if __name__ == "__main__":
    main()
