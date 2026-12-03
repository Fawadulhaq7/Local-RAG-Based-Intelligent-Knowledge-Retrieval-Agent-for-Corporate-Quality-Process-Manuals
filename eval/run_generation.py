"""Step 10: run all 40 questions through both local LLMs and save every answer.

Uses the generator from Step 9 (hybrid bge retriever, 450-token chunks, top 5, refusal
threshold from results/generation_settings.json). Both LLMs see exactly the same chunks.

Run from the project folder (about 1 hour on CPU; Ollama must be running):
    python -m eval.run_generation
    python -m eval.run_generation --llm llama3.2:3b      # one model only

The run is RESUMABLE: answers are saved one line at a time, and a question that is already
in the output file is skipped. If the laptop sleeps or you press Ctrl+C, just run it again.

Outputs:
    results/answers_llama3.2-3b.jsonl, results/answers_qwen2.5-7b.jsonl   one answer per line
    results/generation_summary.csv                                        automatic metrics

Automatic metrics (no human needed; correctness is hand-scored in Step 11):
    answered            answerable questions the model did NOT refuse
    false refusals      answerable questions the model refused (bad: the answer was there)
    correct refusals    unanswerable questions the model refused (good)
    cited               answered questions with at least one valid [S#] citation
    citation page hit   answered questions where a cited chunk is on a gold page
    invalid citations   [S#] tags pointing to a source that was not given
"""

import argparse
import csv
import json
import time
from pathlib import Path

from src.generate import Generator
from src.models import LLM_MODELS
from src.retrieve_hybrid import HybridRetriever
from src.generate import load_settings

QUESTIONS = Path("eval/questions.csv")
OUT = Path("results")


def answers_file(llm: str) -> Path:
    return OUT / f"answers_{llm.replace(':', '-')}.jsonl"


def load_questions() -> list[dict]:
    with QUESTIONS.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        gold = set()
        if r["answerable"] == "yes":
            gold = {(r["doc"], int(p)) for p in r["pages"].split(";") if p.strip()}
            for alt in filter(None, r["alt_sources"].split(";")):
                doc, _, page = alt.strip().rpartition(":")
                gold.add((doc, int(page)))
        r["gold"] = gold
    return rows


def run(llm: str, questions: list[dict], retriever: HybridRetriever) -> None:
    path = answers_file(llm)
    done = set()
    if path.exists():
        done = {json.loads(l)["id"] for l in path.open(encoding="utf-8") if l.strip()}
    todo = [q for q in questions if q["id"] not in done]
    print(f"\n{llm}: {len(done)} already done, {len(todo)} to go")

    gen = Generator(llm=llm, retriever=retriever)
    start = time.time()
    with path.open("a", encoding="utf-8") as f:
        for i, q in enumerate(todo, start=1):
            r = gen.answer(q["question"])
            r.update({"id": q["id"], "split": q["split"], "style": q["style"],
                      "answerable": q["answerable"]})
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()                                    # saved now, so a crash loses nothing
            mark = "REFUSED" if r["refused"] else "answered"
            avg = (time.time() - start) / i
            print(f"  [{i:2}/{len(todo)}] {q['id']} {q['answerable']:3} {mark:8} {r['seconds']:5.1f}s"
                  f"   (about {avg * (len(todo) - i) / 60:.0f} min left)", flush=True)


def summarise(questions: list[dict]) -> None:
    gold = {q["id"]: q["gold"] for q in questions}
    rows = []
    for llm in LLM_MODELS:
        path = answers_file(llm)
        if not path.exists():
            continue
        answers = [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]
        for split in ["test", "dev", "all"]:
            a = [x for x in answers if split == "all" or x["split"] == split]
            ans = [x for x in a if x["answerable"] == "yes"]
            una = [x for x in a if x["answerable"] != "yes"]
            answered = [x for x in ans if not x["refused"]]
            cited = [x for x in answered if x["citations"]]
            page_hit = [x for x in answered
                        if any((c["doc"], p) in gold[x["id"]] for c in x["citations"] for p in c["pages"])]
            rows.append({
                "llm": llm, "split": split,
                "answerable": len(ans), "answered": len(answered),
                "false_refusals": len(ans) - len(answered),
                "unanswerable": len(una), "correct_refusals": sum(x["refused"] for x in una),
                "gate_refusals": sum(x.get("refused_by") == "retrieval gate" for x in a),
                "cited": len(cited), "citation_page_hit": len(page_hit),
                "invalid_citations": sum(len(x["invalid_citations"]) for x in a),
                "avg_seconds": round(sum(x["seconds"] for x in a) / max(len(a), 1), 1),
            })
    if not rows:
        return
    with (OUT / "generation_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print("\nSummary (all 40 questions; test and dev splits are in results/generation_summary.csv):")
    print(f"  {'llm':12} {'answered':>9} {'false ref':>9} {'correct ref':>11} {'cited':>6} "
          f"{'page hit':>8} {'invalid':>7} {'avg s':>6}")
    for r in rows:
        if r["split"] != "all":
            continue
        print(f"  {r['llm']:12} {r['answered']:>4}/{r['answerable']:<4} {r['false_refusals']:>9} "
              f"{r['correct_refusals']:>6}/{r['unanswerable']:<4} {r['cited']:>6} {r['citation_page_hit']:>8} "
              f"{r['invalid_citations']:>7} {r['avg_seconds']:>6}")
    print("\n(answered and page hit count answerable questions; correct ref counts unanswerable ones)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Answer all questions with the local LLMs")
    parser.add_argument("--llm", choices=LLM_MODELS, help="run only this model (default: both)")
    parser.add_argument("--summary-only", action="store_true", help="only recompute the summary")
    args = parser.parse_args()

    questions = load_questions()
    if not args.summary_only:
        settings = load_settings()
        retriever = HybridRetriever(model=settings["retriever_model"], size=settings["chunk_size"])
        for llm in ([args.llm] if args.llm else LLM_MODELS):
            run(llm, questions, retriever)
    summarise(questions)


if __name__ == "__main__":
    main()
