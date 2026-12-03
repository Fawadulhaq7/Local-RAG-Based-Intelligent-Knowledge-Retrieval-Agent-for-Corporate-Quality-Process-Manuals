"""Step 6a: turn every chunk into an embedding and store it in ChromaDB.

Input:  data/processed/chunks_200.jsonl, chunks_450.jsonl   (from src/chunk.py)
Output: chroma_db/  with 4 collections:
        minilm_200, minilm_450, bge_200, bge_450

Run from the project folder (takes a few minutes on CPU):
    python -m src.embed_index

What happens to each chunk:
  1. The tokenizer splits the text into tokens ("corrective" -> "correct", "##ive").
  2. The transformer (a neural network) reads all tokens at once. Self-attention lets
     each token look at every other token, so each word gets a meaning in context.
  3. The token vectors are averaged into ONE vector of 384 numbers for the chunk.
  4. The vector is normalised to length 1, so cosine similarity = dot product.
  5. ChromaDB stores vector + text + metadata (doc, pages) and builds an HNSW index
     for fast nearest-neighbour search, using cosine distance (1 - similarity).
"""

import json
import time
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from src.models import CHROMA_DIR, CHUNK_SIZES, EMBEDDING_MODELS, collection_name

CHUNK_DIR = Path("data/processed")
BATCH = 64          # chunks embedded at once; larger is faster but uses more memory


def load_chunks(size: int) -> list[dict]:
    path = CHUNK_DIR / f"chunks_{size}.jsonl"
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def main() -> None:
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    for short, (model_id, max_tokens, _) in EMBEDDING_MODELS.items():
        print(f"\nLoading {model_id} (reads up to {max_tokens} tokens)")
        model = SentenceTransformer(model_id)

        for size in CHUNK_SIZES:
            chunks = load_chunks(size)
            name = collection_name(short, size)
            start = time.time()

            # Passages are embedded WITHOUT the question prefix (bge uses it for questions only)
            vectors = model.encode(
                [c["text"] for c in chunks],
                batch_size=BATCH,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

            # Rebuild the collection from scratch so reruns never mix old and new chunks
            try:
                client.delete_collection(name)
            except Exception:
                pass
            col = client.create_collection(
                name,
                configuration={"hnsw": {"space": "cosine"}},
                embedding_function=None,          # we give Chroma our own vectors
            )
            col.add(
                ids=[c["chunk_id"] for c in chunks],
                embeddings=vectors.tolist(),
                documents=[c["text"] for c in chunks],
                metadatas=[{
                    "doc": c["doc"],
                    "page": c["page"],
                    "pages": ";".join(str(p) for p in c["pages"]),   # Chroma metadata must be simple values
                    "n_tokens": c["n_tokens"],
                } for c in chunks],
            )
            truncated = sum(1 for c in chunks if c["n_tokens"] > max_tokens - 2)
            print(f"  {name:12} {len(chunks):5} chunks, {vectors.shape[1]} numbers each, "
                  f"{time.time() - start:5.1f}s, cut off by the model: {truncated}")

    print(f"\nSaved to {CHROMA_DIR}/")


if __name__ == "__main__":
    main()
