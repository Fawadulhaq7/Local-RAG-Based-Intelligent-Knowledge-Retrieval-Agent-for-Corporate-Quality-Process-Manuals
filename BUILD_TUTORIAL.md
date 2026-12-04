# Build a local RAG agent from scratch (practice tutorial)

You will rebuild the core of the project by hand, in 8 small Python files. There are about 250 lines in total, and no AI help is needed. Type every line yourself, run the file, and compare your output with the **checkpoint**. Each step reuses the files from the step before.

Time: about 3 to 4 hours the first time, and about 1 hour once you know it.

## Step 0: setup (15 min)

1. Make a folder, e.g. `D:\Projects\rag-practice`, with a `data` folder inside it.
2. Copy the 13 PDFs from `gmp-rag\data\raw` into `data`. Copy `gmp-rag\eval\questions.csv` into the folder itself.
3. In PowerShell, inside the folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install pymupdf rank-bm25 sentence-transformers chromadb transformers ollama
```

4. Install Ollama from ollama.com. Then run `ollama pull llama3.2:3b` (2 GB, once).

**What you learn:** a virtual environment keeps this project's packages separate. Ollama runs LLMs locally and serves them at `http://localhost:11434`.

---

## Step 1: read the PDFs (`ingest.py`)

RAG can only answer from text it can find, so first turn each PDF page into text. **Keep the page number**: it becomes the citation later.

```python
# ingest.py
# Step 1: read every PDF page by page and save the text with its page number.
import json
from pathlib import Path

import pymupdf

records = []
for pdf in sorted(Path("data").glob("*.pdf")):
    with pymupdf.open(pdf) as doc:
        for number, page in enumerate(doc, start=1):
            records.append({"doc": pdf.name, "page": number, "text": page.get_text()})
    print(pdf.name)

with open("pages.jsonl", "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(records), "pages saved")
```

Run: `python ingest.py`
**Checkpoint:** 13 file names, then `332 pages saved`. Open `pages.jsonl`: one JSON object per line.

**Try:** print the text of one page, e.g. `records[50]["text"]`. You will see headers and page numbers mixed in, which is why Step 2 exists.

---

## Step 2: clean the text (`clean.py`)

Headers like "Contains Nonbinding Recommendations" repeat on every page. Search would match them for every question, so remove them. The idea: a line that appears in the **top or bottom 4 lines of at least 30% of a document's pages** is a header or footer. Digits are replaced with `#`, so "Page 12" and "Page 13" count as the same line.

```python
# clean.py
# Step 2: remove headers, footers, page numbers and contents lines.
import json
import re
from collections import Counter, defaultdict

EDGE = 4          # top and bottom 4 lines of a page are the header/footer zone
SHARE = 0.30      # a line in that zone on 30% of a document's pages is a header/footer


def norm(line):
    # "Page 12 of 40" and "Page 13 of 40" should look the same
    return re.sub(r"\d", "#", re.sub(r"\s+", " ", line.strip())).lower()


pages = [json.loads(l) for l in open("pages.jsonl", encoding="utf-8")]
by_doc = defaultdict(list)
for p in pages:
    by_doc[p["doc"]].append(p)

out, before, after = [], 0, 0
for doc, doc_pages in by_doc.items():
    counts = Counter()
    for p in doc_pages:
        lines = [l for l in p["text"].splitlines() if l.strip()]
        counts.update({norm(l) for l in lines[:EDGE] + lines[-EDGE:]})
    repeated = {l for l, n in counts.items() if n >= SHARE * len(doc_pages) and len(doc_pages) >= 4}

    for p in doc_pages:
        lines = [l for l in p["text"].splitlines() if l.strip()]
        kept = []
        for i, line in enumerate(lines):
            edge = i < EDGE or i >= len(lines) - EDGE
            s = line.strip()
            if edge and norm(s) in repeated:
                continue                                     # header or footer
            if re.fullmatch(r"\d{1,4}|[ivxlc]{1,6}", s, re.I):
                continue                                     # page number
            if re.search(r"\.{5,}\s*\d+$", s):
                continue                                     # contents line "Title ..... 22"
            kept.append(s)
        text = "\n".join(kept)
        text = re.sub(r"([a-z])-\n([a-z])", r"\1\2", text)   # "docu-\nmentation" -> "documentation"
        before += len(lines)
        after += len(kept)
        out.append({**p, "text": text})

with open("pages_clean.jsonl", "w", encoding="utf-8") as f:
    for p in out:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(f"lines: {before} -> {after} ({1 - after / before:.0%} removed)")
```

Run: `python clean.py`
**Checkpoint:** about `14854 -> 13758 (7% removed)`.

**Try:** change `SHARE` to `0.1` and see how many more lines go. Is that good or bad? (Too low starts deleting real content.)

---

## Step 3: cut into chunks (`chunk.py`)

A whole page is too long for the embedding model (bge reads at most 512 tokens), and a single sentence is too short to answer from. So pack whole sentences into chunks of about **450 tokens**. Each new chunk **overlaps** the last by about 70 tokens, so a rule on a boundary is complete in at least one chunk. Every chunk keeps the list of pages it touches.

```python
# chunk.py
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
```

Run: `python chunk.py`
**Checkpoint:** about `446 chunks`. The first run downloads the tokenizer (needs internet once).

**Try:** set `SIZE = 200, OVERLAP = 30`. You should get roughly 2.5 times as many chunks.

---

## Step 4: keyword search with BM25 (`bm25_search.py`)

BM25 scores a chunk higher when it contains the question's words, especially **rare** words (like "211.192"), and it does not over-reward long chunks. We lowercase, split into words, keep section numbers whole, and drop common words like "the".

```python
# bm25_search.py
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
```

Run: `python bm25_search.py`
**Checkpoint:** 5 lines like `1 FDA_... [15, 16] 13.82`, each giving the rank, file, pages and score.

**Try:** search for "retesting into compliance". Then try "repeat a test until it passes", which means the same thing but uses other words. BM25 finds the first and struggles with the second. That is its weakness.

---

## Step 5: meaning search with embeddings (`dense_search.py`)

An embedding model turns text into 384 numbers, so that texts with similar meanings get similar vectors. Store one vector per chunk in ChromaDB. A question is embedded the same way, and the closest chunks by **cosine similarity** are returned. bge wants a short instruction in front of **questions only**.

```python
# dense_search.py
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
```

Run: `python dense_search.py`. The first run downloads the model and builds the index in about 1 minute.
**Checkpoint:** `indexed 446 chunks`, then 5 hits with similarities around 0.74 to 0.79. FDA_OOS_2022 p.10 to 11 is among them.

**Try:** delete the `chroma` folder and run again. That rebuilds the index. Then try the paraphrase from Step 4 here.

---

## Step 6: combine both with RRF (`hybrid.py`)

Each method misses different things, so use both. **Reciprocal Rank Fusion** gives every chunk `1 / (60 + rank)` from each list and adds the two. A chunk that is ranked well by both wins. It uses only ranks, so the scales of BM25 scores and cosine similarities do not matter.

```python
# hybrid.py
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
```

Run: `python hybrid.py`
**Checkpoint:** `best similarity 0.785`, and the top 3 are all FDA_OOS_2022 pages 10 to 12.

---

## Step 7: measure it (`evaluate.py`)

Never trust "it looks right". `questions.csv` has 40 questions with the correct file and page. On the 49 answerable **test** questions we compute:

- **Recall@5:** the share of questions where a correct page is in the top 5.
- **MRR@10:** the average of 1/rank of the first correct page (0 if it is not in the top 10).

```python
# evaluate.py
# Step 7: measure retrieval. Is a gold page in the top 5? (Recall@5) How high is it? (MRR)
import csv

from bm25_search import bm25_search
from dense_search import dense_search
from hybrid import hybrid_search


def gold_set(q):
    gold = {(q["doc"], int(p)) for p in q["pages"].split(";")}
    for alt in filter(None, q["alt_sources"].split(";")):        # "FILE.pdf:16" = another correct place
        doc, page = alt.rsplit(":", 1)
        gold.add((doc, int(page)))
    return gold


def first_hit(results, gold):
    for r in results:
        if any((r["doc"], p) in gold for p in r["pages"]):
            return r["rank"]
    return None


questions = [q for q in csv.DictReader(open("questions.csv", encoding="utf-8-sig"))
             if q["split"] == "test" and q["answerable"] == "yes"]
methods = {"bm25": lambda q: bm25_search(q, 10), "dense": lambda q: dense_search(q, 10),
           "hybrid": lambda q: hybrid_search(q, 10)[0]}

for name, search in methods.items():
    ranks = [first_hit(search(q["question"]), gold_set(q)) for q in questions]
    recall5 = sum(r is not None and r <= 5 for r in ranks) / len(ranks)
    mrr = sum(1 / r for r in ranks if r) / len(ranks)
    print(f"{name:7} Recall@5 {recall5:.2f}   MRR@10 {mrr:.2f}   ({len(ranks)} questions)")
```

Run: `python evaluate.py`
**Checkpoint:**
```
bm25    Recall@5 0.69   MRR@10 0.54
dense   Recall@5 0.67   MRR@10 0.57
hybrid  Recall@5 0.80   MRR@10 0.66
```
Hybrid beats either one alone. The full project also gets 0.80; small cleaning differences can shift a question or two.

**Try:** change `k=60` in `rrf` to `k=1` and to `k=1000`, then rerun. Write down what happens. Only tune on `split == "dev"` questions, never on test.

---

## Step 8: answer with a local LLM (`answer.py`)

Now the "generation" part. Give the model the 5 chunks, numbered `[S1]` to `[S5]` with file and page, and strict rules:

- use only these sources;
- cite every sentence;
- copy numbers exactly;
- refuse with one fixed sentence if the answer is not there.

Temperature 0 makes the answer repeatable. A **gate** refuses straight away if even the best chunk is not similar enough (0.595 was tuned on the dev questions). `stream=True` prints the words as they are generated.

```python
# answer.py
# Step 8: let a local LLM answer from the retrieved chunks, with citations, and refuse if unsure.
import re
import sys

import ollama

from hybrid import hybrid_search

REFUSAL = "Not found in the provided manuals."
GATE = 0.595            # below this best similarity, refuse without asking the LLM
SYSTEM = f"""You are an assistant for pharmaceutical GMP quality questions.
Answer ONLY from the numbered sources the user gives you.
Rules:
1. Use only facts stated in the sources. Never add outside knowledge.
2. End every sentence with the source it came from, like [S1] or [S2][S4].
3. Copy numbers, time limits and section numbers exactly as the source writes them.
4. Keep the answer short: at most 4 sentences.
5. If the sources do not contain the answer, reply with exactly this and nothing else:
{REFUSAL}"""


def ask(question, model="llama3.2:3b"):
    chunks, sim = hybrid_search(question, 5)
    if sim < GATE:
        print(REFUSAL, "(gate)")
        return
    sources = "\n\n".join(f"[S{i}] {c['doc']}, page {c['pages'][0]}\n{c['text']}"
                          for i, c in enumerate(chunks, start=1))
    stream = ollama.chat(model=model, stream=True, options={"temperature": 0, "num_ctx": 8192},
                         messages=[{"role": "system", "content": SYSTEM},
                                   {"role": "user", "content": f"Sources:\n\n{sources}\n\nQuestion: {question}\nAnswer:"}])
    answer = ""
    for part in stream:                                   # print each piece as it arrives
        piece = part["message"]["content"]
        answer += piece
        print(piece, end="", flush=True)
    print()
    for n in sorted({int(n) for n in re.findall(r"S\s*(\d+)", answer)}):
        if 1 <= n <= len(chunks):
            print(f"  [S{n}] {chunks[n - 1]['doc']} pages {chunks[n - 1]['pages']}")


if __name__ == "__main__":
    ask(" ".join(sys.argv[1:]) or "Can a lab keep retesting a sample until it gets a passing result?")
```

Make sure Ollama is running (its icon is in the tray). Then:

```powershell
python answer.py
python answer.py "What minimum password length does EU GMP Annex 11 require?"
```

**Checkpoint:** the first answer says that retesting until a pass is "testing into compliance", cites `[S1] FDA_OOS_2022.pdf pages [10, 11]`, and takes about 30 to 40 s on the CPU. The second prints `Not found in the provided manuals.`

**Try:**
- Swap in `model="qwen2.5:7b"` (`ollama pull qwen2.5:7b` first). It is slower, but it invents less.
- Remove rule 5 from the prompt and ask the password question again. Does it invent an answer?

---

## Step 9: what the full project adds

Once these 8 files work, the real project (`gmp-rag`) is the same thing plus:

| Extra | File |
|---|---|
| Better cleaning (printer codes, more checks) | `src/clean.py` |
| Two chunk sizes and two embedding models compared | `src/chunk.py`, `src/embed_index.py` |
| McNemar significance test | `eval/run_retrieval.py` |
| Threshold tuned on dev only | `eval/tune_threshold.py` |
| All 40 questions through both LLMs, scored | `eval/run_generation.py` |
| Website with live streaming, cache and queue | `server.py`, `site/` |
| PDF report built from the result files | `report/make_report.py` |

## Practice drills (no AI)

1. Rebuild Steps 1 to 7 from memory, with this file closed. Aim to match the checkpoint numbers.
2. Add a third method, "bm25 + dense scores added after scaling to 0 to 1", and compare it with RRF in `evaluate.py`.
3. Add `Recall@3` to `evaluate.py`.
4. Make `answer.py` loop over all 40 questions and count the refusals on answerable and on unanswerable questions.
5. Explain out loud, in 1 minute each: chunking, BM25, embeddings, RRF, Recall@5, the gate, and why temperature 0.
