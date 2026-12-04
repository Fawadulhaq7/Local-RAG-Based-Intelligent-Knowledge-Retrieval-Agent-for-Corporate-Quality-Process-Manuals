# Step 6: combine both searches with Reciprocal Rank Fusion (RRF).
from collections import defaultdict

from bm25_search import bm25_search
from dense_search import dense_search

POOL = 50      # take the top 50 from each search, then fuse


def rrf(*lists, k=60):
    score, chunk = defaultdict(float), {}
    for results in lists:
        for r in results:
            score[r["chunk_id"]] += 1 / (k + r["rank"])      # high rank in either list = high score
            chunk[r["chunk_id"]] = r
    best = sorted(score, key=score.get, reverse=True)
    return [{**chunk[c], "rank": i, "score": score[c]} for i, c in enumerate(best, start=1)]


def hybrid_search(query, k=5):
    dense = dense_search(query, POOL)
    fused = rrf(bm25_search(query, POOL), dense)
    return fused[:k], dense[0]["score"]                      # also return the best similarity (for the gate)


if __name__ == "__main__":
    hits, sim = hybrid_search("Can a lab keep retesting a sample until it passes?")
    print("best similarity", round(sim, 3))
    for h in hits:
        print(h["rank"], h["doc"], h["pages"])
