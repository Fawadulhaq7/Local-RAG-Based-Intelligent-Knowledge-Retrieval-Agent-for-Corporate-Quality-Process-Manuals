"""Step 9b: the full RAG answer = retrieve chunks, then a local LLM writes a cited answer.

Pipeline for one question:
  1. RETRIEVE  hybrid search (BM25 + bge, 450-token chunks) returns the top 5 chunks.
  2. GATE      if even the best chunk looks unrelated (embedding similarity below the
               threshold tuned on the dev set), refuse at once. The LLM is not called.
  3. PROMPT    the chunks are numbered [S1]..[S5], with file and page, under strict rules:
               use only these sources, cite every sentence, refuse if the answer is missing.
  4. GENERATE  Ollama runs the LLM on this laptop with temperature 0 (repeatable answers).
  5. CHECK     read the [S#] citations back out of the answer and map them to file + page.
               Citations to sources that do not exist are flagged as invalid.

Use it from the terminal:
    python -m src.generate "Who must review production records before a batch is released?"
    python -m src.generate "your question" --llm llama3.2:3b

Use it from other code (Steps 10 and 14 will do this):
    from src.generate import Generator
    gen = Generator(llm="qwen2.5:7b")
    result = gen.answer("question")       # a dict: answer, refused, citations, sources, ...

The settings (retriever, top_k, threshold) come from results/generation_settings.json,
written by eval/tune_threshold.py. Without that file the defaults below are used.
"""

import argparse
import json
import re
import time
from pathlib import Path

import ollama

from src.models import LLM_MODELS
from src.retrieve_hybrid import HybridRetriever

REFUSAL = "Not found in the provided manuals."
SETTINGS_FILE = Path("results/generation_settings.json")
DEFAULT_SETTINGS = {
    "retriever_model": "bge",    # Step 7 winner: hybrid_bge
    "chunk_size": 450,
    "top_k": 5,                  # Step 7 measured Recall@5, so the LLM sees 5 chunks
    "min_similarity": 0.0,       # 0 = gate off; eval/tune_threshold.py sets the real value
}

SYSTEM_PROMPT = f"""You are an assistant for pharmaceutical GMP quality questions.
Answer ONLY from the numbered sources the user gives you.

Rules:
1. Use only facts stated in the sources. Never add outside knowledge.
2. End every sentence with the source it came from, like [S1] or [S2][S4].
3. Copy numbers, time limits and section numbers exactly as the source writes them.
4. Keep the answer short: at most 4 sentences.
5. If the sources do not contain the answer, reply with exactly this and nothing else:
{REFUSAL}"""

# Long enough for the system prompt + 5 chunks of 450 tokens + the answer.
# Ollama's default context window can be smaller, and it then cuts the prompt silently.
NUM_CTX = 8192
LLM_OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": NUM_CTX}


def load_settings() -> dict:
    if SETTINGS_FILE.exists():
        return {**DEFAULT_SETTINGS, **json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))}
    return dict(DEFAULT_SETTINGS)


def page_label(pages: list[int]) -> str:
    return f"page {pages[0]}" if len(pages) == 1 else f"pages {pages[0]}-{pages[-1]}"


def build_prompt(question: str, chunks: list[dict]) -> str:
    """Number the chunks [S1]..[Sk] so the model can cite them with a short, easy tag."""
    blocks = [f"[S{i}] {c['doc']}, {page_label(c['pages'])}\n{c['text']}"
              for i, c in enumerate(chunks, start=1)]
    return "Sources:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}\nAnswer:"


def extract_citations(answer: str) -> list[int]:
    """Find S-numbers inside brackets: [S1], [S2][S3], [S1, S4] and (S3, 11.13) all work.

    Round brackets are accepted because llama3.2:3b often writes (S3) instead of [S3].
    """
    found = set()
    for inside in re.findall(r"[\[(]([^\])]*)[\])]", answer):
        found.update(int(n) for n in re.findall(r"S\s*(\d+)", inside, flags=re.I))
    return sorted(found)


def is_refusal(answer: str) -> bool:
    return REFUSAL.lower().rstrip(".") in answer.lower()


class Generator:
    def __init__(self, llm: str = "qwen2.5:7b", retriever: HybridRetriever | None = None,
                 settings: dict | None = None):
        self.llm = llm
        self.settings = settings or load_settings()
        # Pass one retriever to several Generators to avoid loading the models twice
        self.retriever = retriever or HybridRetriever(
            model=self.settings["retriever_model"], size=self.settings["chunk_size"])

    def stream(self, question: str):
        """Run the pipeline step by step and yield events as they happen (used by the app).

        Events, in order:
            {"event": "retrieved", "retrieved": [...], "similarity": 0.78, "t": seconds}
            {"event": "token", "text": "The", "t": seconds}           (many; not after a gate refusal)
            {"event": "done", "result": {...same dict as answer()...}}
        """
        start = time.time()
        chunks, similarity = self.retriever.retrieve(question, k=self.settings["top_k"])
        retrieved = [{"source": f"S{i}", "doc": c["doc"], "pages": c["pages"], "chunk_id": c["chunk_id"]}
                     for i, c in enumerate(chunks, start=1)]
        result = {
            "question": question, "llm": self.llm, "similarity": round(similarity, 4),
            "retrieved": retrieved, "citations": [], "invalid_citations": [],
        }
        yield {"event": "retrieved", "retrieved": retrieved, "similarity": similarity,
               "t": round(time.time() - start, 3)}

        # GATE: nothing in the manuals looks related, so refuse without asking the LLM
        if similarity < self.settings["min_similarity"]:
            yield {"event": "done", "result": {**result, "answer": REFUSAL, "refused": True,
                                               "refused_by": "retrieval gate",
                                               "seconds": round(time.time() - start, 2)}}
            return

        text, final = "", {}
        for part in ollama.chat(
            model=self.llm,
            messages=[{"role": "system", "content": SYSTEM_PROMPT},
                      {"role": "user", "content": build_prompt(question, chunks)}],
            options=LLM_OPTIONS,
            keep_alive="60m",                 # keep the model in memory between questions (no reload wait)
            stream=True,                      # tokens arrive one by one as the model writes them
        ):
            piece = part["message"]["content"]
            if piece:
                text += piece
                yield {"event": "token", "text": piece, "t": round(time.time() - start, 3)}
            if part.get("done"):
                final = part

        answer = text.strip()
        refused = is_refusal(answer)
        cited = extract_citations(answer)
        yield {"event": "done", "result": {
            **result,
            "answer": answer,
            "refused": refused,
            "refused_by": "llm" if refused else None,
            "citations": [retrieved[n - 1] for n in cited if 1 <= n <= len(retrieved)],
            "invalid_citations": [f"S{n}" for n in cited if not 1 <= n <= len(retrieved)],
            "prompt_tokens": final.get("prompt_eval_count"),
            "answer_tokens": final.get("eval_count"),
            # Ollama reports durations in nanoseconds
            "reading_seconds": round((final.get("prompt_eval_duration") or 0) / 1e9, 2),
            "writing_seconds": round((final.get("eval_duration") or 0) / 1e9, 2),
            "seconds": round(time.time() - start, 2),
        }}

    def answer(self, question: str) -> dict:
        """The whole pipeline in one call: returns the final result dict."""
        for event in self.stream(question):
            if event["event"] == "done":
                return event["result"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the GMP manuals a question")
    parser.add_argument("question", help="the question, in quotes")
    parser.add_argument("--llm", default="qwen2.5:7b", choices=LLM_MODELS)
    args = parser.parse_args()

    r = Generator(llm=args.llm).answer(args.question)
    print(f"Q: {r['question']}\n")
    print(f"A: {r['answer']}\n")
    if r["refused"]:
        print(f"Refused by: {r['refused_by']}  (best similarity {r['similarity']:.3f})")
    for c in r["citations"]:
        print(f"  [{c['source']}] {c['doc']}, {page_label(c['pages'])}")
    if r["invalid_citations"]:
        print(f"  Invalid citations: {', '.join(r['invalid_citations'])}")
    print(f"\n{r['llm']}, {r['seconds']}s, best similarity {r['similarity']:.3f}")


if __name__ == "__main__":
    main()
