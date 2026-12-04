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
