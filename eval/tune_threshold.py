"""Step 9c: choose the refusal threshold, using the DEV split only.

The question: "If even the best chunk looks this unrelated, should we refuse without
asking the LLM?" The signal is the best cosine similarity from the bge embedding search.

Rule used (simple and defensible in a viva):
    threshold = lowest similarity of any ANSWERABLE dev question - MARGIN
So the gate never blocks a dev question that has an answer. Wrongly blocking a real
question is worse than letting an unanswerable one through, because the LLM still has
its own refusal rule as a second line of defence.

The test split is never looked at here. Tuning on test would make the test score
look better than it really is (data leakage).

Run from the project folder:
    python -m eval.tune_threshold

Output: results/generation_settings.json (read by src/generate.py)
"""

import csv
import json
from pathlib import Path

from src.generate import DEFAULT_SETTINGS, SETTINGS_FILE
from src.retrieve_hybrid import HybridRetriever

QUESTIONS = Path("eval/questions.csv")
MARGIN = 0.02


def main() -> None:
    with QUESTIONS.open(encoding="utf-8-sig", newline="") as f:
        dev = [r for r in csv.DictReader(f) if r["split"] == "dev"]

    settings = dict(DEFAULT_SETTINGS)
    retriever = HybridRetriever(model=settings["retriever_model"], size=settings["chunk_size"])

    rows = []
    for q in dev:
        _, sim = retriever.retrieve(q["question"], k=settings["top_k"])
        rows.append((sim, q["id"], q["answerable"], q["question"]))
    rows.sort(reverse=True)

    print(f"DEV split, {len(rows)} questions, best bge similarity (highest first):\n")
    for sim, qid, ans, text in rows:
        print(f"  {sim:.3f}  {qid}  {'answerable  ' if ans == 'yes' else 'UNANSWERABLE'}  {text[:70]}")

    answerable = [s for s, _, a, _ in rows if a == "yes"]
    unanswerable = [s for s, _, a, _ in rows if a != "yes"]
    threshold = round(min(answerable) - MARGIN, 3)
    blocked = sum(1 for s in unanswerable if s < threshold)

    print(f"\nLowest answerable similarity:    {min(answerable):.3f}")
    print(f"Highest unanswerable similarity: {max(unanswerable):.3f}")
    print(f"Threshold = {min(answerable):.3f} - {MARGIN} = {threshold}")
    print(f"Gate blocks {blocked} of {len(unanswerable)} unanswerable dev questions "
          f"and 0 of {len(answerable)} answerable ones.")
    if blocked < len(unanswerable):
        print("The rest look as relevant as real questions (near misses), "
              "so the LLM's own refusal has to catch them.")

    with Path("results/threshold_dev.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "answerable", "similarity", "question"])
        for sim, qid, ans, text in rows:
            w.writerow([qid, ans, round(sim, 4), text])

    settings["min_similarity"] = threshold
    SETTINGS_FILE.parent.mkdir(exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    print(f"\nSaved {SETTINGS_FILE}")


if __name__ == "__main__":
    main()
