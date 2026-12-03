"""Step 7: retrieval experiments. No LLM needed.

Compares every retrieval setup on the labelled questions:
    methods:     bm25, minilm, bge, hybrid_minilm (BM25 + MiniLM), hybrid_bge (BM25 + bge)
    chunk sizes: 200, 450
    metrics:     Recall@3, Recall@5 (did the correct page reach the top 3 / top 5?)
                 MRR@10 (1 / rank of the first correct result, averaged; 0 if not in top 10)

Only ANSWERABLE questions are scored here (unanswerable ones have no correct page;
they are used in the generation steps). The TEST split is the reported result; the DEV
split is shown separately and is the only one you may tune on.

Run from the project folder (needs chroma_db/ from src/embed_index.py):
    python -m eval.run_retrieval

Outputs:
    results/retrieval_summary.csv        one row per setup and split
    results/retrieval_per_question.csv   rank of the correct page for every question and setup
    results/retrieval_by_style.csv       Recall@5 by question style (test split)
    results/retrieval_recall5.png        bar chart of Recall@5 (test split)
"""

import csv
from collections import defaultdict
from math import comb
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # draw charts to files, no window
import matplotlib.pyplot as plt

from src.models import CHUNK_SIZES
from src.retrieve_bm25 import BM25Retriever
from src.retrieve_dense import DenseRetriever

QUESTIONS = Path("eval/questions.csv")
OUT = Path("results")
TOP_K = 10            # how deep we look for MRR
POOL = 50             # how many results each retriever gives to the hybrid fusion
RRF_K = 60            # standard constant in Reciprocal Rank Fusion


def load_questions() -> list[dict]:
    with QUESTIONS.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["answerable"] == "yes"]
    for r in rows:
        gold = {(r["doc"], int(p)) for p in r["pages"].split(";") if p.strip()}
        for alt in filter(None, r["alt_sources"].split(";")):
            doc, _, page = alt.strip().rpartition(":")
            gold.add((doc, int(page)))
        r["gold"] = gold
    return rows


def rrf(*ranked_lists: list[dict], k: int = RRF_K) -> list[dict]:
    """Reciprocal Rank Fusion: score(chunk) = sum over lists of 1 / (k + rank)."""
    scores, by_id = defaultdict(float), {}
    for results in ranked_lists:
        for r in results:
            scores[r["chunk_id"]] += 1.0 / (k + r["rank"])
            by_id[r["chunk_id"]] = r
    fused = sorted(scores, key=scores.get, reverse=True)
    return [{**by_id[cid], "rank": i, "score": scores[cid]} for i, cid in enumerate(fused, start=1)]


def first_correct_rank(results: list[dict], gold: set) -> int | None:
    for r in results:
        if any((r["doc"], p) in gold for p in r["pages"]):
            return r["rank"]
    return None


def mcnemar_p(a_hits: list[bool], b_hits: list[bool]) -> float:
    """Exact two-sided McNemar test on paired hit/miss results."""
    only_a = sum(1 for a, b in zip(a_hits, b_hits) if a and not b)
    only_b = sum(1 for a, b in zip(a_hits, b_hits) if b and not a)
    n = only_a + only_b
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(0, min(only_a, only_b) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    questions = load_questions()
    print(f"{len(questions)} answerable questions "
          f"({sum(q['split'] == 'test' for q in questions)} test, "
          f"{sum(q['split'] == 'dev' for q in questions)} dev)\n")

    ranks = {}                                   # (method, size) -> {question id: rank or None}
    for size in CHUNK_SIZES:
        bm25 = BM25Retriever(size=size)
        dense = {m: DenseRetriever(model=m, size=size) for m in ["minilm", "bge"]}
        for q in questions:
            lists = {"bm25": bm25.search(q["question"], k=POOL)}
            for m, retr in dense.items():
                lists[m] = retr.search(q["question"], k=POOL)
            lists["hybrid_minilm"] = rrf(lists["bm25"], lists["minilm"])
            lists["hybrid_bge"] = rrf(lists["bm25"], lists["bge"])
            for method, results in lists.items():
                ranks.setdefault((method, size), {})[q["id"]] = first_correct_rank(results[:TOP_K], q["gold"])
        print(f"size {size}: done")

    # ---- summary table ----
    summary = []
    for (method, size), qr in ranks.items():
        for split in ["test", "dev"]:
            ids = [q["id"] for q in questions if q["split"] == split]
            rs = [qr[i] for i in ids]
            summary.append({
                "split": split, "method": method, "chunk_size": size, "n": len(ids),
                "recall@3": sum(1 for r in rs if r and r <= 3) / len(ids),
                "recall@5": sum(1 for r in rs if r and r <= 5) / len(ids),
                "mrr@10": sum(1 / r for r in rs if r) / len(ids),
                "hits@5": sum(1 for r in rs if r and r <= 5),
            })
    with (OUT / "retrieval_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        for row in summary:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})

    # ---- per-question ranks (for error analysis) ----
    setups = sorted(ranks)
    with (OUT / "retrieval_per_question.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "split", "style", "question"] + [f"{m}_{s}" for m, s in setups])
        for q in questions:
            w.writerow([q["id"], q["split"], q["style"], q["question"]] +
                       [ranks[s][q["id"]] or "" for s in setups])

    # ---- Recall@5 by style, test split ----
    test_q = [q for q in questions if q["split"] == "test"]
    styles = ["literal", "paraphrased", "scenario"]
    with (OUT / "retrieval_by_style.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "chunk_size"] + [f"{s} (n={sum(q['style'] == s for q in test_q)})" for s in styles])
        for (method, size) in setups:
            row = [method, size]
            for s in styles:
                ids = [q["id"] for q in test_q if q["style"] == s]
                hits = sum(1 for i in ids if ranks[(method, size)][i] and ranks[(method, size)][i] <= 5)
                row.append(f"{hits}/{len(ids)}")
            w.writerow(row)

    # ---- print the test table ----
    test_rows = sorted((r for r in summary if r["split"] == "test"),
                       key=lambda r: (-r["recall@5"], -r["mrr@10"]))
    print(f"\nTEST split ({test_rows[0]['n']} answerable questions), best first:")
    print(f"  {'method':14} {'size':>4}  {'R@3':>5}  {'R@5':>5}  {'MRR@10':>6}  hits@5")
    for r in test_rows:
        print(f"  {r['method']:14} {r['chunk_size']:>4}  {r['recall@3']:5.2f}  {r['recall@5']:5.2f}  "
              f"{r['mrr@10']:6.2f}  {r['hits@5']}/{r['n']}")

    # ---- is the best setup significantly better than BM25 at the same size? ----
    best = test_rows[0]
    ids = [q["id"] for q in test_q]
    def hits(method, size):
        return [bool(ranks[(method, size)][i] and ranks[(method, size)][i] <= 5) for i in ids]
    p = mcnemar_p(hits(best["method"], best["chunk_size"]), hits("bm25", best["chunk_size"]))
    print(f"\nMcNemar test, {best['method']}_{best['chunk_size']} vs bm25_{best['chunk_size']} "
          f"(Recall@5, test): p = {p:.3f}  ({'significant' if p < 0.05 else 'not significant'} at 0.05)")

    # ---- chart ----
    methods = ["bm25", "minilm", "bge", "hybrid_minilm", "hybrid_bge"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    width = 0.38
    for j, size in enumerate(CHUNK_SIZES):
        vals = [next(r["recall@5"] for r in summary
                     if r["split"] == "test" and r["method"] == m and r["chunk_size"] == size) for m in methods]
        xs = [i + (j - 0.5) * width for i in range(len(methods))]
        bars = ax.bar(xs, vals, width, label=f"{size}-token chunks")
        ax.bar_label(bars, labels=[f"{v:.2f}" for v in vals], fontsize=8, padding=2)
    ax.set_xticks(range(len(methods)), methods)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Recall@5 (test)")
    ax.set_title("Did the correct page reach the top 5?")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "retrieval_recall5.png", dpi=150)
    print(f"\nSaved results to {OUT}/")


if __name__ == "__main__":
    main()
