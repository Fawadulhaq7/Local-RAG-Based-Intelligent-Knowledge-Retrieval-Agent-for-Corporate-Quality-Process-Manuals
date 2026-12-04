# Step 3: split the pages into overlapping chunks of about 450 tokens.
import json
import re
from collections import defaultdict

from transformers import AutoTokenizer

SIZE, OVERLAP = 450, 70
tok = AutoTokenizer.from_pretrained("BAAI/bge-small-en-v1.5")   # same tokenizer as the embedding model


def n_tokens(text):
    return len(tok(text, add_special_tokens=False)["input_ids"])


# a sentence ends at . ? ! ; followed by a space and a capital, digit or "(" ("211.192" is not split)
SENT = re.compile(r"(?<=[.?!;])\s+(?=[A-Z0-9(])")

by_doc = defaultdict(list)
for l in open("pages_clean.jsonl", encoding="utf-8"):
    p = json.loads(l)
    by_doc[p["doc"]].append(p)

chunks = []
for doc, pages in by_doc.items():
    # 1. sentences, each remembering its page
    sents = []
    for p in pages:
        for s in SENT.split(re.sub(r"\s*\n\s*", " ", p["text"])):
            if s.strip():
                words = s.split()
                while words:                       # cut very long "sentences" (tables) into pieces
                    piece, words = words[:250], words[250:]
                    s2 = " ".join(piece)
                    sents.append({"text": s2, "page": p["page"], "n": n_tokens(s2)})
    # 2. pack sentences into chunks; start the next chunk a little before the end (overlap)
    start = 0
    while start < len(sents):
        end, total = start, 0
        while end < len(sents) and total + sents[end]["n"] <= SIZE:
            total += sents[end]["n"]
            end += 1
        end = max(end, start + 1)
        group = sents[start:end]
        chunks.append({"chunk_id": f"{doc}::{len(chunks):04d}", "doc": doc,
                       "pages": sorted({s["page"] for s in group}),
                       "text": " ".join(s["text"] for s in group)})
        if end >= len(sents):
            break
        back, carried = end, 0
        while back - 1 > start and carried < OVERLAP:
            back -= 1
            carried += sents[back]["n"]
        start = back if back > start else end

with open("chunks.jsonl", "w", encoding="utf-8") as f:
    for c in chunks:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
print(len(chunks), "chunks")
