"""Step 6b: semantic search with embeddings (the neural network retriever).

Needs chroma_db/ built by src/embed_index.py.

Use it from the terminal:
    python -m src.retrieve_dense "What should we do so the same problem doesn't happen again?"
    python -m src.retrieve_dense "your question" --model bge --size 450 --k 3

Use it from other code (Step 7 will do this):
    from src.retrieve_dense import DenseRetriever
    retriever = DenseRetriever(model="bge", size=200)
    results = retriever.search("question", k=5)

Results have the same shape as BM25Retriever.search(), so they can be compared directly.
"""

import argparse

import chromadb
from sentence_transformers import SentenceTransformer

from src.models import CHROMA_DIR, EMBEDDING_MODELS, collection_name


class DenseRetriever:
    def __init__(self, model: str = "minilm", size: int = 200):
        model_id, _, self.query_prefix = EMBEDDING_MODELS[model]
        self.encoder = SentenceTransformer(model_id)
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.collection = client.get_collection(collection_name(model, size))

    def search(self, query: str, k: int = 5) -> list[dict]:
        """Return the k most similar chunks, best first. score = cosine similarity."""
        vector = self.encoder.encode([self.query_prefix + query], normalize_embeddings=True)
        res = self.collection.query(query_embeddings=vector.tolist(), n_results=k)
        results = []
        for rank, (cid, text, meta, dist) in enumerate(zip(
                res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]), start=1):
            results.append({
                "rank": rank,
                "score": 1.0 - dist,                 # Chroma returns cosine DISTANCE; similarity = 1 - distance
                "chunk_id": cid,
                "doc": meta["doc"],
                "page": meta["page"],
                "pages": [int(p) for p in meta["pages"].split(";")],
                "text": text,
            })
        return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Semantic search over the GMP chunks")
    parser.add_argument("query", help="the question, in quotes")
    parser.add_argument("--model", default="minilm", choices=list(EMBEDDING_MODELS))
    parser.add_argument("--size", type=int, default=200, choices=[200, 450])
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    retriever = DenseRetriever(model=args.model, size=args.size)
    print(f"Searching with {args.model} (size {args.size}) for: {args.query}\n")
    for r in retriever.search(args.query, k=args.k):
        pages = ", ".join(str(p) for p in r["pages"])
        print(f"#{r['rank']}  similarity {r['score']:.3f}  {r['doc']}  page {pages}")
        print(f"    {r['text'][:200]}...\n")


if __name__ == "__main__":
    main()
