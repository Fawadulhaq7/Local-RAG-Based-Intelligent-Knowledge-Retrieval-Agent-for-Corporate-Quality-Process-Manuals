# Step 5: meaning search with embeddings (bge-small) stored in ChromaDB.
import json

import chromadb
from sentence_transformers import SentenceTransformer

MODEL = SentenceTransformer("BAAI/bge-small-en-v1.5")
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "   # bge wants this on queries
db = chromadb.PersistentClient(path="chroma")
col = db.get_or_create_collection("chunks", metadata={"hnsw:space": "cosine"})

if col.count() == 0:                                     # build the index once
    chunks = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
    vectors = MODEL.encode([c["text"] for c in chunks], normalize_embeddings=True,
                           batch_size=32, show_progress_bar=True)
    for i in range(0, len(chunks), 500):                 # Chroma takes at most a few thousand per call
        part = chunks[i:i + 500]
        col.add(ids=[c["chunk_id"] for c in part], embeddings=vectors[i:i + 500].tolist(),
                documents=[c["text"] for c in part],
                metadatas=[{"doc": c["doc"], "pages": ",".join(map(str, c["pages"]))} for c in part])
    print("indexed", col.count(), "chunks")


def dense_search(query, k=5):
    q = MODEL.encode([QUERY_PREFIX + query], normalize_embeddings=True).tolist()
    res = col.query(query_embeddings=q, n_results=k)
    hits = []
    for r, (cid, text, meta, dist) in enumerate(zip(res["ids"][0], res["documents"][0],
                                                    res["metadatas"][0], res["distances"][0]), start=1):
        hits.append({"chunk_id": cid, "doc": meta["doc"], "pages": [int(x) for x in meta["pages"].split(",")],
                     "text": text, "rank": r, "score": 1 - dist})      # cosine similarity = 1 - distance
    return hits


if __name__ == "__main__":
    for hit in dense_search("Can a lab keep retesting a sample until it passes?"):
        print(hit["rank"], hit["doc"], hit["pages"], round(hit["score"], 3))
