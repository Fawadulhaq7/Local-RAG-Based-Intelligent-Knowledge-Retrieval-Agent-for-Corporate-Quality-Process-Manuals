"""Faithfulness of every generated answer, following the RAGAS definition (Es et al., 2023).

    faithfulness = supported statements / all statements in the answer

A local judge LLM (qwen2.5:7b via Ollama, temperature 0, JSON output) splits each answer
into short factual statements and marks each one as supported or not by the 5 passages the
answering model was given. Refusals are skipped (they make no claims).
This is the RAGAS method run fully locally, without the ragas/langchain packages.

Run from the project folder (after eval/run_generation.py; about 1 minute per answer on CPU):
    python -m eval.faithfulness

Resumable like run_generation. Outputs:
    results/faithfulness_<llm>.jsonl   statements and verdicts per answer
    results/faithfulness_summary.csv   mean faithfulness per LLM and split
"""

import csv
import json
from pathlib import Path

import ollama

from src.generate import load_settings
from src.models import LLM_MODELS

JUDGE = "qwen2.5:7b"
OUT = Path("results")

JUDGE_PROMPT = """You check whether an answer is supported by source passages.

Sources:
{sources}

Answer to check:
{answer}

Instructions:
1. Split the answer into short, self-contained factual statements. Ignore citation tags like [S1].
2. For each statement, decide if the sources directly state or clearly imply it.
3. Reply with JSON only, in this form:
{{"statements": [{{"text": "statement", "supported": true}}]}}"""


def answers_file(llm: str) -> Path:
    return OUT / f"answers_{llm.replace(':', '-')}.jsonl"


def out_file(llm: str) -> Path:
    return OUT / f"faithfulness_{llm.replace(':', '-')}.jsonl"


def judge(answer: str, passages: list[str]) -> list[dict]:
    sources = "\n\n".join(f"[S{i}] {p}" for i, p in enumerate(passages, start=1))
    res = ollama.chat(model=JUDGE, format="json",
                      messages=[{"role": "user", "content": JUDGE_PROMPT.format(sources=sources, answer=answer)}],
                      options={"temperature": 0, "seed": 42, "num_ctx": 8192})
    try:
        items = json.loads(res["message"]["content"]).get("statements", [])
        return [{"text": str(s.get("text", "")), "supported": bool(s.get("supported"))}
                for s in items if isinstance(s, dict)]
    except (json.JSONDecodeError, AttributeError):
        return []


def main() -> None:
    size = load_settings()["chunk_size"]
    chunk_text = {}
    for line in open(f"data/processed/chunks_{size}.jsonl", encoding="utf-8"):
        c = json.loads(line)
        chunk_text[c["chunk_id"]] = c["text"]

    rows = []
    for llm in LLM_MODELS:
        if not answers_file(llm).exists():
            continue
        answers = [json.loads(l) for l in answers_file(llm).open(encoding="utf-8") if l.strip()]
        done = {}
        if out_file(llm).exists():
            done = {json.loads(l)["id"]: json.loads(l) for l in out_file(llm).open(encoding="utf-8") if l.strip()}
        todo = [a for a in answers if not a["refused"] and a["id"] not in done]
        print(f"{llm}: {len(done)} judged, {len(todo)} to go (refusals skipped)", flush=True)
        with out_file(llm).open("a", encoding="utf-8") as f:
            for i, a in enumerate(todo, start=1):
                statements = judge(a["answer"], [chunk_text[s["chunk_id"]] for s in a["retrieved"]])
                n = len(statements)
                rec = {"id": a["id"], "split": a["split"], "answerable": a["answerable"],
                       "statements": statements, "n_statements": n,
                       "faithfulness": round(sum(s["supported"] for s in statements) / n, 3) if n else None}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                done[a["id"]] = rec
                print(f"  [{i}/{len(todo)}] {a['id']} faithfulness {rec['faithfulness']}", flush=True)

        for split in ["test", "dev", "all"]:
            scored = [r for r in done.values() if r["faithfulness"] is not None
                      and (split == "all" or r["split"] == split)]
            rows.append({"llm": llm, "split": split, "answers_judged": len(scored),
                         "mean_faithfulness": round(sum(r["faithfulness"] for r in scored) / len(scored), 3)
                         if scored else "",
                         "fully_faithful": sum(r["faithfulness"] == 1.0 for r in scored)})

    with (OUT / "faithfulness_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
