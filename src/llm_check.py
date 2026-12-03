"""Step 8: check that Ollama and both local LLMs work, and how fast they are on this laptop.

Needs: Ollama installed and running (it starts with Windows), and the models pulled:
    ollama pull llama3.2:3b
    ollama pull qwen2.5:7b

Run from the project folder:
    python -m src.llm_check

What it does for each model:
  1. Sends one small RAG-style prompt: a short passage + a question.
  2. temperature 0 = always pick the most likely next token, so answers are repeatable.
  3. Prints the answer, the time taken, and the speed in tokens per second.
  4. Sends a question the passage cannot answer, to see if the model refuses.
"""

import time

import ollama

from src.models import LLM_MODELS

PASSAGE = (
    "[FDA_21CFR211_2025.pdf, page 20] § 211.192 Production record review. "
    "All drug product production and control records, including those for packaging and labeling, "
    "shall be reviewed and approved by the quality control unit to determine compliance with all "
    "established, approved written procedures before a batch is released or distributed."
)

SYSTEM = (
    "You answer questions using ONLY the given passages. Cite the source as [file, page]. "
    "If the passages do not contain the answer, reply exactly: Not found in the provided manuals."
)

QUESTIONS = [
    "Who must review production records before a batch is released?",      # answerable
    "How many days does a company have to finish an OOS investigation?",   # not in the passage
]


def ask(model: str, question: str) -> tuple[str, float, float]:
    """Return (answer, seconds, tokens per second)."""
    start = time.time()
    res = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Passages:\n{PASSAGE}\n\nQuestion: {question}"},
        ],
        options={"temperature": 0, "seed": 42},
    )
    seconds = time.time() - start
    # Ollama reports how many tokens it generated and how long generation took (in nanoseconds)
    tok_per_s = res["eval_count"] / (res["eval_duration"] / 1e9)
    return res["message"]["content"].strip(), seconds, tok_per_s


def main() -> None:
    installed = {m["model"] for m in ollama.list()["models"]}
    for model in LLM_MODELS:
        if model not in installed:
            print(f"{model}: NOT INSTALLED. Run: ollama pull {model}\n")
            continue
        print(f"=== {model} ===")
        for q in QUESTIONS:
            answer, seconds, speed = ask(model, q)
            print(f"Q: {q}\nA: {answer}\n   ({seconds:.1f}s total, {speed:.1f} tokens/s)\n")


if __name__ == "__main__":
    main()
