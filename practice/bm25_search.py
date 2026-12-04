# Step 4: keyword search with BM25.
import json
import re

from rank_bm25 import BM25Okapi

STOP = set("a an and are as at be by for from has have how in is it its of on or should the this to "
           "what when which who why will with must can does do".split())
WORD = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")        # keeps section numbers like 211.192 whole


def tokenize(text):
    return [w for w in WORD.findall(text.lower()) if w not in STOP]


CHUNKS = [json.loads(l) for l in open("chunks.jsonl", encoding="utf-8")]
BM25 = BM25Okapi([tokenize(c["text"]) for c in CHUNKS])


def bm25_search(query, k=5):
    scores = BM25.get_scores(tokenize(query))
    best = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
    return [{**CHUNKS[i], "rank": r, "score": float(scores[i])} for r, i in enumerate(best, start=1)]


if __name__ == "__main__":
    for hit in bm25_search("Under 21 CFR 211.192, who must review production records?"):
        print(hit["rank"], hit["doc"], hit["pages"], round(hit["score"], 2))
