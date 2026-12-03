"""Record real, timed answer streams for the project page's live replay.

For a few questions, both LLMs answer through the normal pipeline with streaming on, and
every token is saved with the time it arrived. The project page replays these traces at
their true speed, so the "live" demo shows exactly what happened on this laptop.

Run from the project folder (Ollama running, nothing else using the CPU, about 5 minutes):
    python -m eval.record_traces

Output: results/traces.json
"""

import csv
import json
import platform
import time
from pathlib import Path

from src.generate import Generator, load_settings
from src.models import LLM_MODELS
from src.retrieve_hybrid import HybridRetriever

QUESTION_IDS = ["Q17", "Q31", "Q35"]       # answerable literal-ish, scenario, unanswerable near miss
OUT = Path("results/traces.json")


def main() -> None:
    with open("eval/questions.csv", encoding="utf-8-sig", newline="") as f:
        questions = {r["id"]: r for r in csv.DictReader(f)}
    settings = load_settings()
    retriever = HybridRetriever(model=settings["retriever_model"], size=settings["chunk_size"])
    gens = {m: Generator(llm=m, retriever=retriever, settings=settings) for m in LLM_MODELS}

    for m in LLM_MODELS:                       # warm-up: load each model into memory first,
        gens[m].answer("What is GMP?")         # so the traces measure answering, not loading

    traces = []
    for qid in QUESTION_IDS:
        q = questions[qid]
        for m in LLM_MODELS:
            tokens, retrieved_at, result = [], None, None
            for ev in gens[m].stream(q["question"]):
                if ev["event"] == "retrieved":
                    retrieved_at = ev["t"]
                    similarity = ev["similarity"]
                elif ev["event"] == "token":
                    tokens.append([ev["t"], ev["text"]])
                else:
                    result = ev["result"]
            traces.append({
                "id": qid, "llm": m, "question": q["question"], "style": q["style"],
                "answerable": q["answerable"], "gold_doc": q["doc"], "gold_pages": q["pages"],
                "retrieved_at": retrieved_at, "similarity": round(similarity, 4), "tokens": tokens,
                "result": {k: result[k] for k in ("answer", "refused", "refused_by", "citations", "retrieved",
                                                  "seconds", "answer_tokens", "prompt_tokens",
                                                  "reading_seconds", "writing_seconds")},
            })
            print(f"{qid} {m:12} {result['seconds']:5.1f}s  first token {tokens[0][0] if tokens else '-'}s  "
                  f"{'REFUSED' if result['refused'] else 'answered'}", flush=True)

    OUT.write_text(json.dumps({"recorded": time.strftime("%Y-%m-%d %H:%M"),
                               "machine": f"{platform.processor() or platform.machine()}, CPU only",
                               "traces": traces}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
