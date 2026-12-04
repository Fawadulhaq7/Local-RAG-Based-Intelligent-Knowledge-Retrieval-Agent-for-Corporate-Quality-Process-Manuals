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
